from decimal import Decimal
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from apps.inventory.models import Inventory
from apps.orders.models import ReturnRequest, Shipment, SubOrder
from apps.orders.serializers import SubOrderSerializer
from apps.sellers.models import SellerProfile, SellerSettlement, TransactionLedger
from apps.sellers.serializers import (
    ReturnRequestSerializer,
    SellerInventorySerializer,
    SellerOnboardingSerializer,
    SellerProfileSerializer,
    SellerSettlementSerializer,
    SellerSubOrderTransitionSerializer,
    TransactionLedgerSerializer,
    resolve_commission_rate,
)
from apps.users.permissions import IsSeller, IsVerifiedSeller

ALLOWED_SELLER_TRANSITIONS = {
    SubOrder.Status.PLACED: {SubOrder.Status.CONFIRMED, SubOrder.Status.CANCELLED},
    SubOrder.Status.CONFIRMED: {SubOrder.Status.PACKED, SubOrder.Status.CANCELLED},
    SubOrder.Status.PACKED: {SubOrder.Status.SHIPPED},
    SubOrder.Status.SHIPPED: {SubOrder.Status.OUT_FOR_DELIVERY, SubOrder.Status.DELIVERED},
    SubOrder.Status.OUT_FOR_DELIVERY: {SubOrder.Status.DELIVERED},
}


class SellerOnboardingView(APIView):
    """Allows an authenticated SELLER user to submit or view their KYC onboarding profile."""

    permission_classes = [IsSeller]

    def get(self, request):
        profile = SellerProfile.objects.filter(user=request.user).prefetch_related("documents").first()
        if not profile:
            return Response({"detail": "Seller profile not submitted yet."}, status=status.HTTP_404_NOT_FOUND)
        return Response(SellerProfileSerializer(profile).data)

    def post(self, request):
        if hasattr(request.user, "seller_profile"):
            return Response({"detail": "Seller profile already exists."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = SellerOnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = serializer.save(user=request.user, kyc_status=SellerProfile.KycStatus.PENDING)
        log_audit_event(
            actor=request.user,
            action="SELLER_ONBOARDING_SUBMITTED",
            entity_type="SellerProfile",
            entity_id=str(profile.id),
            after_state={"store_name": profile.store_name, "kyc_status": profile.kyc_status},
            request=request,
        )
        return Response(SellerProfileSerializer(profile).data, status=status.HTTP_201_CREATED)


class SellerDashboardView(APIView):
    """Sales, order, and low-stock KPIs scoped strictly to the verified seller."""

    permission_classes = [IsVerifiedSeller]

    def get(self, request):
        seller = request.user.seller_profile
        sub_orders = SubOrder.objects.filter(seller=seller)
        gross_sales = sub_orders.exclude(
            status__in=[SubOrder.Status.CANCELLED, SubOrder.Status.PENDING_PAYMENT]
        ).aggregate(total=Sum("subtotal"))["total"] or Decimal("0.00")

        low_stock_count = Inventory.objects.filter(
            variant__product__seller=seller,
            stock_on_hand__lte=F("stock_reserved") + F("low_stock_threshold"),
        ).count()

        return Response(
            {
                "store_name": seller.store_name,
                "kyc_status": seller.kyc_status,
                "gross_sales": str(gross_sales),
                "total_orders": sub_orders.count(),
                "pending_orders": sub_orders.filter(
                    status__in=[SubOrder.Status.PLACED, SubOrder.Status.CONFIRMED, SubOrder.Status.PACKED]
                ).count(),
                "delivered_orders": sub_orders.filter(status=SubOrder.Status.DELIVERED).count(),
                "low_stock_variants": low_stock_count,
            }
        )


class SellerInventoryViewSet(viewsets.GenericViewSet):
    """List and update stock levels for the verified seller's variants."""

    serializer_class = SellerInventorySerializer
    permission_classes = [IsVerifiedSeller]

    def get_queryset(self):
        return Inventory.objects.filter(variant__product__seller=self.request.user.seller_profile).select_related(
            "variant__product"
        )

    def list(self, request):
        qs = self.get_queryset()
        return Response(self.get_serializer(qs, many=True).data)

    def partial_update(self, request, pk=None):
        inv = get_object_or_404(self.get_queryset(), variant_id=pk)
        serializer = self.get_serializer(inv, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        new_stock = serializer.validated_data.get("stock_on_hand", inv.stock_on_hand)
        if new_stock < inv.stock_reserved:
            return Response(
                {"stock_on_hand": ["Cannot reduce stock below currently reserved quantity."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save()
        return Response(serializer.data)


class SellerSubOrderListView(generics.ListAPIView):
    """List suborders belonging exclusively to the authenticated verified seller."""

    serializer_class = SubOrderSerializer
    permission_classes = [IsVerifiedSeller]
    filterset_fields = ("status",)

    def get_queryset(self):
        return (
            SubOrder.objects.filter(seller=self.request.user.seller_profile)
            .prefetch_related("items", "shipments")
            .order_by("-created_at")
        )


class SellerSubOrderTransitionView(APIView):
    """Enforces valid suborder state transitions, creates shipments, and records commission ledger on delivery."""

    permission_classes = [IsVerifiedSeller]

    @transaction.atomic
    def post(self, request, pk):
        seller = request.user.seller_profile
        sub_order = get_object_or_404(SubOrder.objects.select_for_update(), id=pk, seller=seller)

        serializer = SellerSubOrderTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_status = serializer.validated_data["status"]

        allowed = ALLOWED_SELLER_TRANSITIONS.get(sub_order.status, set())
        if target_status not in allowed:
            return Response(
                {"detail": f"Invalid transition from {sub_order.status} to {target_status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if target_status == SubOrder.Status.SHIPPED:
            carrier = serializer.validated_data.get("carrier_name")
            tracking = serializer.validated_data.get("tracking_number")
            if not carrier or not tracking:
                return Response(
                    {"detail": "carrier_name and tracking_number are required to mark as SHIPPED."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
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

            rate = resolve_commission_rate(seller, sub_order)
            commission = ((sub_order.subtotal * rate) / Decimal("100")).quantize(Decimal("0.01"))
            net_amount = (sub_order.subtotal - commission).quantize(Decimal("0.01"))
            sub_order.commission_rate = rate
            sub_order.commission_amount = commission
            sub_order.seller_net_amount = net_amount

            last_entry = TransactionLedger.objects.filter(seller=seller).order_by("-created_at").first()
            current_bal = last_entry.balance_after if last_entry else Decimal("0.00")
            after_sale = current_bal + sub_order.subtotal
            TransactionLedger.objects.create(
                seller=seller,
                sub_order=sub_order,
                entry_type=TransactionLedger.EntryType.SALE_CREDIT,
                amount=sub_order.subtotal,
                balance_after=after_sale,
            )
            TransactionLedger.objects.create(
                seller=seller,
                sub_order=sub_order,
                entry_type=TransactionLedger.EntryType.COMMISSION_DEBIT,
                amount=commission,
                balance_after=after_sale - commission,
            )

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

        prev_status = sub_order.status
        sub_order.status = target_status
        sub_order.save()

        log_audit_event(
            actor=request.user,
            action="SUBORDER_TRANSITION",
            entity_type="SubOrder",
            entity_id=str(sub_order.id),
            before_state={"status": prev_status},
            after_state={"status": target_status},
            request=request,
        )
        return Response(SubOrderSerializer(sub_order).data)


class SellerReturnListView(generics.ListAPIView):
    serializer_class = ReturnRequestSerializer
    permission_classes = [IsVerifiedSeller]

    def get_queryset(self):
        return ReturnRequest.objects.filter(sub_order__seller=self.request.user.seller_profile).select_related(
            "sub_order", "user"
        )


class SellerReturnReviewView(APIView):
    permission_classes = [IsVerifiedSeller]

    def post(self, request, pk):
        ret = get_object_or_404(ReturnRequest, id=pk, sub_order__seller=request.user.seller_profile)
        decision = request.data.get("status")
        if decision not in [ReturnRequest.Status.APPROVED, ReturnRequest.Status.REJECTED]:
            return Response({"status": ["Must be APPROVED or REJECTED."]}, status=status.HTTP_400_BAD_REQUEST)
        ret.status = decision
        ret.reviewed_by = request.user
        ret.save(update_fields=["status", "reviewed_by", "updated_at"])
        return Response(ReturnRequestSerializer(ret).data)


class SellerSettlementReportView(APIView):
    """Commission & settlement report for the verified seller."""

    permission_classes = [IsVerifiedSeller]

    def get(self, request):
        seller = request.user.seller_profile
        settlements = SellerSettlement.objects.filter(seller=seller).order_by("-created_at")
        ledger = TransactionLedger.objects.filter(seller=seller).select_related("sub_order").order_by("-created_at")[:50]
        last_entry = ledger[0] if ledger else None
        return Response(
            {
                "current_balance": str(last_entry.balance_after if last_entry else Decimal("0.00")),
                "settlements": SellerSettlementSerializer(settlements, many=True).data,
                "ledger": TransactionLedgerSerializer(ledger, many=True).data,
            }
        )
