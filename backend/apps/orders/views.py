from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from apps.inventory.models import Inventory
from apps.orders.models import Order, ReturnRequest, SubOrder
from apps.orders.serializers import CheckoutSerializer, OrderSerializer, SubOrderSerializer
from apps.orders.services import create_checkout_order
from apps.payments.razorpay_client import get_razorpay_key_id
from apps.sellers.serializers import ReturnRequestSerializer
from apps.users.permissions import IsCustomer


class CheckoutView(APIView):
    """Creates Parent Order, Seller SubOrders, reserves/commits inventory, and initiates payment."""

    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        idempotency_key = request.headers.get("Idempotency-Key") or serializer.validated_data.get("idempotency_key")
        if not idempotency_key:
            return Response(
                {"detail": "Idempotency-Key header or idempotency_key is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = create_checkout_order(
            user=request.user,
            address_id=serializer.validated_data["address_id"],
            payment_method=serializer.validated_data["payment_method"],
            idempotency_key=idempotency_key,
            request=request,
        )
        order = result["order"]
        payment = result["payment"]

        payload = {
            "order": OrderSerializer(order).data,
            "payment": {
                "gateway": payment.gateway,
                "status": payment.status,
                "amount": str(payment.amount),
                "currency": payment.currency,
                "razorpay_order_id": payment.razorpay_order_id,
                "razorpay_key_id": get_razorpay_key_id() if payment.gateway == "RAZORPAY" else None,
            },
            "idempotent_replay": result["idempotent_replay"],
        }
        return Response(payload, status=status.HTTP_200_OK if result["idempotent_replay"] else status.HTTP_201_CREATED)


class CustomerOrderListView(generics.ListAPIView):
    """List authenticated customer's parent orders."""

    serializer_class = OrderSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .prefetch_related("sub_orders__items", "sub_orders__shipments", "sub_orders__seller")
            .order_by("-created_at")
        )


class CustomerOrderDetailView(generics.RetrieveAPIView):
    """Retrieve a single customer order by order_number."""

    serializer_class = OrderSerializer
    permission_classes = [IsCustomer]
    lookup_field = "order_number"

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related(
            "sub_orders__items", "sub_orders__shipments", "sub_orders__seller"
        )


class CustomerSubOrderCancelView(APIView):
    """Allows a customer to cancel a PLACED or CONFIRMED suborder and restore inventory."""

    permission_classes = [IsCustomer]

    @transaction.atomic
    def post(self, request, pk):
        sub_order = get_object_or_404(
            SubOrder.objects.select_for_update().select_related("order"),
            id=pk,
            order__user=request.user,
        )
        if sub_order.status not in [SubOrder.Status.PLACED, SubOrder.Status.CONFIRMED]:
            return Response(
                {"detail": f"Cannot cancel suborder in {sub_order.status} status."},
                status=status.HTTP_400_BAD_REQUEST,
            )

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
        sub_order.status = SubOrder.Status.CANCELLED
        sub_order.save(update_fields=["status", "updated_at"])
        log_audit_event(
            actor=request.user,
            action="CUSTOMER_CANCELLED_SUBORDER",
            entity_type="SubOrder",
            entity_id=str(sub_order.id),
            before_state={"status": prev},
            after_state={"status": SubOrder.Status.CANCELLED},
            request=request,
        )
        return Response(SubOrderSerializer(sub_order).data)


class CustomerReturnRequestView(APIView):
    """Allows a customer to request a return on a DELIVERED suborder."""

    permission_classes = [IsCustomer]

    @transaction.atomic
    def post(self, request, pk):
        sub_order = get_object_or_404(
            SubOrder.objects.select_for_update().select_related("order"),
            id=pk,
            order__user=request.user,
        )
        if sub_order.status != SubOrder.Status.DELIVERED:
            return Response(
                {"detail": "Returns can only be requested for DELIVERED suborders."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reason = request.data.get("reason", "").strip()
        if not reason:
            return Response({"reason": ["Return reason is required."]}, status=status.HTTP_400_BAD_REQUEST)

        ret = ReturnRequest.objects.create(
            sub_order=sub_order,
            order_item_id=request.data.get("order_item"),
            user=request.user,
            reason=reason,
            description=request.data.get("description", ""),
        )
        sub_order.status = SubOrder.Status.RETURN_REQUESTED
        sub_order.save(update_fields=["status", "updated_at"])
        return Response(ReturnRequestSerializer(ret).data, status=status.HTTP_201_CREATED)


class CustomerOrderInvoiceView(APIView):
    """Returns structured invoice data for a customer's order."""

    permission_classes = [IsCustomer]

    def get(self, request, order_number):
        order = get_object_or_404(
            Order.objects.prefetch_related("sub_orders__items", "sub_orders__seller"),
            order_number=order_number,
            user=request.user,
        )
        return Response(
            {
                "invoice_number": f"INV-{order.order_number}",
                "order_number": order.order_number,
                "issued_at": order.created_at,
                "customer_name": request.user.full_name,
                "customer_email": request.user.email,
                "shipping_address": order.shipping_address_snapshot,
                "payment_method": order.payment_method,
                "payment_status": order.payment_status,
                "subtotal": str(order.subtotal),
                "discount_total": str(order.discount_total),
                "shipping_total": str(order.shipping_total),
                "tax_total": str(order.tax_total),
                "grand_total": str(order.grand_total),
                "sub_orders": OrderSerializer(order).data["sub_orders"],
            }
        )
