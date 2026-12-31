from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import log_audit_event
from apps.cart.models import Cart
from apps.inventory.models import Inventory, StockReservation
from apps.orders.models import Order, SubOrder
from apps.payments.models import Payment, PaymentWebhookEvent
from apps.payments.razorpay_client import verify_checkout_signature
from apps.promotions.models import Coupon, CouponUsage


def _commit_reserved_stock(order: Order) -> None:
    """Convert HELD StockReservations to COMMITTED and deduct stock_on_hand & stock_reserved."""
    reservations = list(
        StockReservation.objects.select_for_update()
        .filter(order=order, status=StockReservation.Status.HELD)
        .order_by("variant_id")
    )
    if not reservations:
        return
    variant_ids = [r.variant_id for r in reservations]
    inventories = {
        inv.variant_id: inv
        for inv in Inventory.objects.select_for_update().filter(variant_id__in=variant_ids).order_by("variant_id")
    }
    for res in reservations:
        inv = inventories[res.variant_id]
        inv.stock_on_hand -= res.quantity
        inv.stock_reserved -= res.quantity
        inv.save(update_fields=["stock_on_hand", "stock_reserved", "updated_at"])
        res.status = StockReservation.Status.COMMITTED
        res.save(update_fields=["status"])


def _release_reserved_stock(order: Order) -> None:
    """Release HELD StockReservations back to available stock."""
    reservations = list(
        StockReservation.objects.select_for_update()
        .filter(order=order, status=StockReservation.Status.HELD)
        .order_by("variant_id")
    )
    if not reservations:
        return
    variant_ids = [r.variant_id for r in reservations]
    inventories = {
        inv.variant_id: inv
        for inv in Inventory.objects.select_for_update().filter(variant_id__in=variant_ids).order_by("variant_id")
    }
    for res in reservations:
        inv = inventories[res.variant_id]
        inv.stock_reserved = max(0, inv.stock_reserved - res.quantity)
        inv.save(update_fields=["stock_reserved", "updated_at"])
        res.status = StockReservation.Status.RELEASED
        res.save(update_fields=["status"])


@transaction.atomic
def capture_razorpay_payment(
    *,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str = "",
    from_webhook: bool = False,
    user=None,
    raw_payload: dict | None = None,
    request=None,
) -> Order:
    """
    Server-side payment verification & idempotent order activation.
    Never trusts frontend success without HMAC signature verification.
    """
    payment = (
        Payment.objects.select_for_update()
        .select_related("order__user", "order__coupon")
        .filter(razorpay_order_id=razorpay_order_id)
        .first()
    )
    if not payment:
        raise ValidationError({"razorpay_order_id": "Payment order not found."})

    order = payment.order
    if user is not None and order.user_id != user.id:
        raise ValidationError({"detail": "You do not have permission to verify this payment."})

    if not from_webhook:
        if not verify_checkout_signature(
            razorpay_order_id=razorpay_order_id,
            razorpay_payment_id=razorpay_payment_id,
            razorpay_signature=razorpay_signature,
        ):
            raise ValidationError({"razorpay_signature": "Invalid payment signature."})

    # Idempotent replay guard
    if payment.status == Payment.Status.CAPTURED:
        return order

    _commit_reserved_stock(order)

    payment.razorpay_payment_id = razorpay_payment_id
    if razorpay_signature:
        payment.razorpay_signature = razorpay_signature
    payment.status = Payment.Status.CAPTURED
    if raw_payload:
        payment.raw_payload = raw_payload
    payment.save()

    order.payment_status = Order.PaymentStatus.PAID
    order.save(update_fields=["payment_status", "updated_at"])
    order.sub_orders.update(status=SubOrder.Status.PLACED)

    if order.coupon and not CouponUsage.objects.filter(coupon=order.coupon, user=order.user, order=order).exists():
        CouponUsage.objects.create(coupon=order.coupon, user=order.user, order=order)
        Coupon.objects.filter(id=order.coupon_id).update(used_count=F("used_count") + 1)

    cart = Cart.objects.filter(user=order.user).first()
    if cart:
        cart.items.all().delete()
        cart.coupon = None
        cart.save(update_fields=["coupon", "updated_at"])

    log_audit_event(
        actor=order.user,
        action="PAYMENT_CAPTURED",
        entity_type="Order",
        entity_id=str(order.id),
        after_state={"razorpay_payment_id": razorpay_payment_id, "from_webhook": from_webhook},
        request=request,
    )
    return order


@transaction.atomic
def fail_razorpay_payment(
    *,
    razorpay_order_id: str,
    user=None,
    raw_payload: dict | None = None,
    request=None,
) -> Order:
    """Marks payment as FAILED, cancels pending suborders, and releases reserved stock."""
    payment = (
        Payment.objects.select_for_update()
        .select_related("order__user")
        .filter(razorpay_order_id=razorpay_order_id)
        .first()
    )
    if not payment:
        raise ValidationError({"razorpay_order_id": "Payment order not found."})

    order = payment.order
    if user is not None and order.user_id != user.id:
        raise ValidationError({"detail": "You do not have permission to modify this payment."})

    # Never downgrade an already captured payment
    if payment.status == Payment.Status.CAPTURED:
        return order

    if payment.status != Payment.Status.FAILED:
        _release_reserved_stock(order)
        payment.status = Payment.Status.FAILED
        if raw_payload:
            payment.raw_payload = raw_payload
        payment.save()

        order.payment_status = Order.PaymentStatus.FAILED
        order.save(update_fields=["payment_status", "updated_at"])
        order.sub_orders.filter(status=SubOrder.Status.PENDING_PAYMENT).update(status=SubOrder.Status.CANCELLED)

        log_audit_event(
            actor=order.user,
            action="PAYMENT_FAILED",
            entity_type="Order",
            entity_id=str(order.id),
            after_state={"razorpay_order_id": razorpay_order_id},
            request=request,
        )
    return order


def process_webhook_event(*, event_id: str, event_type: str, payload: dict, request=None) -> bool:
    """
    Idempotently processes Razorpay webhook events.
    Returns True if processed now, False if duplicate.
    """
    try:
        event, created = PaymentWebhookEvent.objects.get_or_create(
            event_id=event_id,
            defaults={"event_type": event_type, "payload": payload, "processed": False},
        )
    except IntegrityError:
        return False

    if not created and event.processed:
        return False

    payment_entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
    rzp_order_id = payment_entity.get("order_id")
    rzp_payment_id = payment_entity.get("id")

    if event_type == "payment.captured" and rzp_order_id and rzp_payment_id:
        capture_razorpay_payment(
            razorpay_order_id=rzp_order_id,
            razorpay_payment_id=rzp_payment_id,
            from_webhook=True,
            raw_payload=payload,
            request=request,
        )
    elif event_type == "payment.failed" and rzp_order_id:
        fail_razorpay_payment(
            razorpay_order_id=rzp_order_id,
            raw_payload=payload,
            request=request,
        )

    event.processed = True
    event.processed_at = timezone.now()
    event.save(update_fields=["processed", "processed_at"])
    return True
