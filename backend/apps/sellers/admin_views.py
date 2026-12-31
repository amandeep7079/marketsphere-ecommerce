from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from apps.catalog.models import Product
from apps.inventory.models import Inventory
from apps.notifications.models import Notification
from apps.orders.models import Order, Shipment, SubOrder
from apps.orders.serializers import OrderSerializer, SubOrderSerializer
from apps.payments.models import Payment, Refund
from apps.sellers.models import CommissionRule, SellerProfile, TransactionLedger
from apps.sellers.serializers import CommissionRuleSerializer, SellerProfileSerializer, SellerSubOrderTransitionSerializer
from apps.sellers.views import ALLOWED_SELLER_TRANSITIONS
from apps.users.models import User
from apps.users.permissions import HasAdminPermission
from apps.users.serializers import UserSerializer


class AdminPaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)

    class Meta:
        model = Payment
        fields = ("id", "order_number", "gateway", "razorpay_order_id", "razorpay_payment_id", "amount", "status", "created_at")


class AdminRefundSerializer(serializers.ModelSerializer):
    sub_order_number = serializers.CharField(source="sub_order.sub_order_number", read_only=True)

    class Meta:
        model = Refund
        fields = ("id", "payment", "sub_order", "sub_order_number", "razorpay_refund_id", "amount", "status", "reason", "created_at")
        read_only_fields = ("id", "status", "razorpay_refund_id", "created_at")


class AdminDashboardView(APIView):
    """Marketplace-wide operational and financial analytics."""

    permission_classes = [HasAdminPermission("analytics.view")]

    def get(self, request):
        gmv = Order.objects.exclude(payment_status=Order.PaymentStatus.FAILED).aggregate(total=Sum("grand_total"))["total"] or Decimal("0.00")
        commission_rev = SubOrder.objects.filter(status=SubOrder.Status.DELIVERED).aggregate(total=Sum("commission_amount"))["total"] or Decimal("0.00")
        refund_total = Refund.objects.filter(status=Refund.Status.PROCESSED).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        return Response(
            {
                "gmv": str(gmv),
                "commission_revenue": str(commission_rev),
                "total_refunds": str(refund_total),
                "total_orders": Order.objects.count(),
                "total_customers": User.objects.filter(role=User.Role.CUSTOMER).count(),
                "approved_sellers": SellerProfile.objects.filter(kyc_status=SellerProfile.KycStatus.APPROVED).count(),
                "pending_sellers": SellerProfile.objects.filter(kyc_status=SellerProfile.KycStatus.PENDING).count(),
                "pending_products": Product.objects.filter(approval_status=Product.ApprovalStatus.PENDING).count(),
            }
        )


class AdminCustomerViewSet(viewsets.ReadOnlyModelViewSet):
    """Admin customer directory and account active/block toggle."""

    serializer_class = UserSerializer
    permission_classes = [HasAdminPermission("users.manage")]
    search_fields = ("email", "full_name", "phone")

    def get_queryset(self):
        return User.objects.filter(role=User.Role.CUSTOMER).select_related("customer_profile").order_by("-created_at")

    @action(detail=True, methods=["patch"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        customer = self.get_object()
        prev = customer.is_active
        customer.is_active = not customer.is_active
        customer.save(update_fields=["is_active", "updated_at"])
        log_audit_event(
            actor=request.user,
            action="CUSTOMER_STATUS_TOGGLED",
            entity_type="User",
            entity_id=str(customer.id),
            before_state={"is_active": prev},
            after_state={"is_active": customer.is_active},
            request=request,
        )
        return Response(UserSerializer(customer).data)


class AdminSellerViewSet(viewsets.ReadOnlyModelViewSet):
    """Admin seller directory and KYC verification workflow."""

    queryset = SellerProfile.objects.select_related("user").prefetch_related("documents").order_by("-created_at")
    serializer_class = SellerProfileSerializer
    permission_classes = [HasAdminPermission("sellers.verify")]
    filterset_fields = ("kyc_status",)
    search_fields = ("store_name", "gstin", "user__email")

    @action(detail=True, methods=["patch"], url_path="verify")
    def verify(self, request, pk=None):
        seller = self.get_object()
        new_status = request.data.get("kyc_status")
        valid_statuses = [
            SellerProfile.KycStatus.APPROVED,
            SellerProfile.KycStatus.REJECTED,
            SellerProfile.KycStatus.SUSPENDED,
        ]
        if new_status not in valid_statuses:
            return Response(
                {"kyc_status": [f"Must be one of {valid_statuses}."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        prev = seller.kyc_status
        seller.kyc_status = new_status
        seller.rejection_reason = request.data.get("rejection_reason", "")
        if new_status == SellerProfile.KycStatus.APPROVED:
            seller.verified_at = timezone.now()
        seller.save()

        log_audit_event(
            actor=request.user,
            action="SELLER_KYC_UPDATED",
            entity_type="SellerProfile",
            entity_id=str(seller.id),
            before_state={"kyc_status": prev},
            after_state={"kyc_status": new_status},
            request=request,
        )
        return Response(SellerProfileSerializer(seller).data)


class AdminOrderListView(generics.ListAPIView):
    queryset = (
        Order.objects.select_related("user")
        .prefetch_related("sub_orders__items", "sub_orders__seller")
        .order_by("-created_at")
    )
    serializer_class = OrderSerializer
    permission_classes = [HasAdminPermission("orders.manage")]
    filterset_fields = ("payment_status", "payment_method")
    search_fields = ("order_number", "user__email", "user__full_name")


class AdminPaymentListView(generics.ListAPIView):
    queryset = Payment.objects.select_related("order").order_by("-created_at")
    serializer_class = AdminPaymentSerializer
    permission_classes = [HasAdminPermission("orders.manage")]
    filterset_fields = ("status", "gateway")


class AdminRefundViewSet(viewsets.GenericViewSet):
    """List and process refunds for orders/suborders with ledger reversal."""

    queryset = Refund.objects.select_related("payment", "sub_order").order_by("-created_at")
    serializer_class = AdminRefundSerializer
    permission_classes = [HasAdminPermission("refunds.manage")]

    def list(self, request):
        return Response(self.get_serializer(self.get_queryset(), many=True).data)

    @transaction.atomic
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        payment = serializer.validated_data["payment"]
        sub_order = serializer.validated_data["sub_order"]
        amount = serializer.validated_data["amount"]

        if sub_order.order_id != payment.order_id:
            return Response({"detail": "SubOrder does not belong to this Payment's Order."}, status=status.HTTP_400_BAD_REQUEST)
        if amount > sub_order.subtotal:
            return Response({"amount": ["Refund amount exceeds SubOrder subtotal."]}, status=status.HTTP_400_BAD_REQUEST)

        refund = Refund.objects.create(
            payment=payment,
            sub_order=sub_order,
            amount=amount,
            reason=serializer.validated_data.get("reason", ""),
            status=Refund.Status.PROCESSED,
        )

        order = payment.order
        order.payment_status = (
            Order.PaymentStatus.REFUNDED if amount >= order.grand_total else Order.PaymentStatus.PARTIALLY_REFUNDED
        )
        order.save(update_fields=["payment_status", "updated_at"])

        last_entry = TransactionLedger.objects.filter(seller=sub_order.seller).order_by("-created_at").first()
        current_bal = last_entry.balance_after if last_entry else Decimal("0.00")
        TransactionLedger.objects.create(
            seller=sub_order.seller,
            sub_order=sub_order,
            entry_type=TransactionLedger.EntryType.REFUND_DEBIT,
            amount=amount,
            balance_after=current_bal - amount,
        )

        log_audit_event(
            actor=request.user,
            action="REFUND_PROCESSED",
            entity_type="Refund",
            entity_id=str(refund.id),
            after_state={"amount": str(amount), "sub_order": sub_order.sub_order_number},
            request=request,
        )
        return Response(self.get_serializer(refund).data, status=status.HTTP_201_CREATED)


class AdminCommissionRuleViewSet(viewsets.ModelViewSet):
    """Admin CRUD for platform, category, and seller commission rules."""

    queryset = CommissionRule.objects.select_related("category", "seller").order_by("-created_at")
    serializer_class = CommissionRuleSerializer
    permission_classes = [HasAdminPermission("commissions.manage")]


class AdminSubOrderTransitionView(APIView):
    """Allows Admin to progress or cancel any suborder and create shipment tracking."""

    permission_classes = [HasAdminPermission("orders.manage")]

    @transaction.atomic
    def post(self, request, pk):
        sub_order = get_object_or_404(SubOrder.objects.select_for_update(), id=pk)
        serializer = SellerSubOrderTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_status = serializer.validated_data["status"]

        allowed = dict(ALLOWED_SELLER_TRANSITIONS)
        allowed[SubOrder.Status.PENDING_PAYMENT] = {SubOrder.Status.CONFIRMED, SubOrder.Status.CANCELLED}
        if target_status not in allowed.get(sub_order.status, set()):
            return Response(
                {"detail": f"Invalid transition from {sub_order.status} to {target_status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if target_status == SubOrder.Status.SHIPPED:
            carrier = serializer.validated_data.get("carrier_name") or "Standard Courier"
            tracking = serializer.validated_data.get("tracking_number")
            if not tracking:
                return Response({"detail": "tracking_number is required for SHIPPED."}, status=status.HTTP_400_BAD_REQUEST)
            Shipment.objects.create(
                sub_order=sub_order,
                carrier_name=carrier,
                tracking_number=tracking,
                status=Shipment.Status.IN_TRANSIT,
                shipped_at=timezone.now(),
            )

        if target_status == SubOrder.Status.DELIVERED:
            now = timezone.now()
            sub_order.delivered_at = now
            sub_order.shipments.update(status=Shipment.Status.DELIVERED, delivered_at=now)

        if target_status == SubOrder.Status.CANCELLED:
            items = list(sub_order.items.all().order_by("variant_id"))
            variant_ids = [i.variant_id for i in items]
            inventories = {
                inv.variant_id: inv
                for inv in Inventory.objects.select_for_update().filter(variant_id__in=variant_ids).order_by("variant_id")
            }
            for item in items:
                inv = inventories.get(item.variant_id)
                if inv:
                    inv.stock_on_hand += item.quantity
                    inv.save(update_fields=["stock_on_hand", "updated_at"])

        prev = sub_order.status
        sub_order.status = target_status
        sub_order.save()

        if target_status == SubOrder.Status.DELIVERED and sub_order.order.payment_method == Order.PaymentMethod.COD:
            if not sub_order.order.sub_orders.exclude(status=SubOrder.Status.DELIVERED).exists():
                sub_order.order.payment_status = Order.PaymentStatus.PAID
                sub_order.order.save(update_fields=["payment_status", "updated_at"])

        Notification.objects.create(
            user=sub_order.order.user,
            title=f"Order {sub_order.order.order_number} Updated",
            body=f"Your order ({sub_order.sub_order_number}) status is now {target_status}.",
            metadata={"order_number": sub_order.order.order_number, "status": target_status},
        )
        log_audit_event(
            actor=request.user,
            action="ADMIN_SUBORDER_TRANSITION",
            entity_type="SubOrder",
            entity_id=str(sub_order.id),
            before_state={"status": prev},
            after_state={"status": target_status},
            request=request,
        )
        return Response(SubOrderSerializer(sub_order).data)
