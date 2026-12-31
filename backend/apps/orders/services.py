from decimal import Decimal
import uuid
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import log_audit_event
from apps.cart.models import Cart
from apps.cart.services import calculate_cart_summary
from apps.inventory.models import Inventory, StockReservation
from apps.orders.models import Order, OrderItem, SubOrder
from apps.payments.models import Payment
from apps.payments.razorpay_client import create_razorpay_order
from apps.promotions.models import Coupon, CouponUsage
from apps.users.models import Address

RESERVATION_TTL_MINUTES = 15
MAX_COD_ORDER_TOTAL = Decimal("50000.00")


def _generate_order_number() -> str:
    return f"ORD-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"


def _allocate_item_amounts(items: list, subtotal: Decimal, coupon_discount: Decimal) -> dict:
    """Compute per-variant tax and discount allocations matching calculate_cart_summary."""
    allocations = {}
    for item in items:
        line_sub = Decimal(item["line_subtotal"])
        item_discount = Decimal("0.00")
        if subtotal > Decimal("0.00") and coupon_discount > Decimal("0.00"):
            item_discount = ((line_sub / subtotal) * coupon_discount).quantize(Decimal("0.01"))
        item_tax = Decimal(item["tax_amount"])
        allocations[item["variant_id"]] = {
            "discount": item_discount,
            "tax": item_tax,
        }
    return allocations


@transaction.atomic
def create_checkout_order(*, user, address_id, payment_method: str, idempotency_key: str, request=None) -> dict:
    """
    Atomically validates cart & stock with row-level locks (SELECT FOR UPDATE),
    creates Parent Order + Seller SubOrders, reserves/commits inventory,
    and initializes Razorpay or COD payment.
    """
    existing_order = (
        Order.objects.filter(user=user, idempotency_key=idempotency_key)
        .prefetch_related("payments", "sub_orders")
        .first()
    )
    if existing_order:
        payment = existing_order.payments.first()
        return {
            "order": existing_order,
            "payment": payment,
            "idempotent_replay": True,
        }

    address = Address.objects.filter(id=address_id, user=user).first()
    if not address:
        raise ValidationError({"address_id": "Valid delivery address not found."})

    cart = Cart.objects.filter(user=user).select_related("coupon").first()
    if not cart:
        raise ValidationError({"detail": "Your shopping cart is empty."})

    summary_data = calculate_cart_summary(cart)
    if summary_data["item_count"] == 0:
        raise ValidationError({"detail": "Your shopping cart is empty."})
    if summary_data["has_unavailable_items"]:
        raise ValidationError({"detail": "Some items in your cart are unavailable or out of stock."})

    summary = summary_data["summary"]
    grand_total = Decimal(summary["grand_total"])
    subtotal = Decimal(summary["subtotal"])
    coupon_discount = Decimal(summary["coupon_discount"])
    shipping_total = Decimal(summary["shipping_total"])
    tax_total = Decimal(summary["tax_total"])

    if payment_method == Order.PaymentMethod.COD and grand_total > MAX_COD_ORDER_TOTAL:
        raise ValidationError({"payment_method": f"Cash on Delivery is unavailable for orders above ₹{MAX_COD_ORDER_TOTAL}."})

    # Collect all items and lock Inventory rows in deterministic variant_id order to prevent deadlocks
    all_items = [item for group in summary_data["seller_groups"] for item in group["items"]]
    variant_ids = sorted({item["variant_id"] for item in all_items})
    inventories = {
        str(inv.variant_id): inv
        for inv in Inventory.objects.select_for_update().filter(variant_id__in=variant_ids).order_by("variant_id")
    }

    for item in all_items:
        inv = inventories.get(item["variant_id"])
        if not inv or inv.available_stock < item["quantity"]:
            raise ValidationError({"detail": f"Insufficient stock for {item['title']} ({item['sku']})."})

    address_snapshot = {
        "label": address.label,
        "recipient_name": address.recipient_name,
        "phone": address.phone,
        "line1": address.line1,
        "line2": address.line2,
        "city": address.city,
        "state": address.state,
        "postal_code": address.postal_code,
        "country": address.country,
    }

    order = Order.objects.create(
        order_number=_generate_order_number(),
        user=user,
        coupon=cart.coupon if summary_data["coupon"] else None,
        shipping_address_snapshot=address_snapshot,
        subtotal=subtotal,
        discount_total=coupon_discount,
        shipping_total=shipping_total,
        tax_total=tax_total,
        grand_total=grand_total,
        payment_method=payment_method,
        payment_status=Order.PaymentStatus.PENDING,
        idempotency_key=idempotency_key,
    )

    allocations = _allocate_item_amounts(all_items, subtotal, coupon_discount)
    initial_sub_status = SubOrder.Status.PLACED if payment_method == Order.PaymentMethod.COD else SubOrder.Status.PENDING_PAYMENT

    for idx, group in enumerate(summary_data["seller_groups"], start=1):
        g_sub = Decimal(group["subtotal"])
        g_ship = Decimal(group["shipping_fee"])
        g_disc = sum((allocations[i["variant_id"]]["discount"] for i in group["items"]), Decimal("0.00"))
        g_tax = sum((allocations[i["variant_id"]]["tax"] for i in group["items"]), Decimal("0.00"))

        sub_order = SubOrder.objects.create(
            sub_order_number=f"{order.order_number}-S{idx}",
            order=order,
            seller_id=group["seller_id"],
            status=initial_sub_status,
            subtotal=g_sub,
            discount_allocated=g_disc,
            shipping_fee=g_ship,
            tax_total=g_tax,
        )

        for item in group["items"]:
            alloc = allocations[item["variant_id"]]
            OrderItem.objects.create(
                sub_order=sub_order,
                variant_id=item["variant_id"],
                product_snapshot={
                    "title": item["title"],
                    "sku": item["sku"],
                    "attributes": item["attributes"],
                    "image_url": item["image_url"],
                },
                quantity=item["quantity"],
                unit_price=Decimal(item["unit_price"]),
                tax_amount=alloc["tax"],
                discount_allocated=alloc["discount"],
                line_total=Decimal(item["line_subtotal"]),
            )

    # Update inventory: commit immediately for COD, reserve for Razorpay
    expires_at = timezone.now() + timezone.timedelta(minutes=RESERVATION_TTL_MINUTES)
    for item in all_items:
        inv = inventories[item["variant_id"]]
        qty = item["quantity"]
        if payment_method == Order.PaymentMethod.COD:
            inv.stock_on_hand -= qty
            inv.save(update_fields=["stock_on_hand", "updated_at"])
        else:
            inv.stock_reserved += qty
            inv.save(update_fields=["stock_reserved", "updated_at"])
            StockReservation.objects.create(
                variant_id=item["variant_id"],
                order=order,
                quantity=qty,
                status=StockReservation.Status.HELD,
                expires_at=expires_at,
            )

    if payment_method == Order.PaymentMethod.COD:
        payment = Payment.objects.create(
            order=order,
            gateway="COD",
            amount=grand_total,
            currency="INR",
            status=Payment.Status.CREATED,
        )
        if order.coupon:
            CouponUsage.objects.create(coupon=order.coupon, user=user, order=order)
            Coupon.objects.filter(id=order.coupon_id).update(used_count=F("used_count") + 1)
        cart.items.all().delete()
        cart.coupon = None
        cart.save(update_fields=["coupon", "updated_at"])
        log_audit_event(
            actor=user,
            action="ORDER_CREATED_COD",
            entity_type="Order",
            entity_id=str(order.id),
            after_state={"order_number": order.order_number, "grand_total": str(grand_total)},
            request=request,
        )
    else:
        amount_paise = int((grand_total * 100).to_integral_value())
        rzp_order = create_razorpay_order(amount_paise=amount_paise, receipt=order.order_number)
        payment = Payment.objects.create(
            order=order,
            gateway="RAZORPAY",
            razorpay_order_id=rzp_order["id"],
            amount=grand_total,
            currency=rzp_order.get("currency", "INR"),
            status=Payment.Status.CREATED,
            raw_payload=rzp_order,
        )
        log_audit_event(
            actor=user,
            action="ORDER_CREATED_RAZORPAY",
            entity_type="Order",
            entity_id=str(order.id),
            after_state={"order_number": order.order_number, "razorpay_order_id": rzp_order["id"]},
            request=request,
        )

    return {
        "order": order,
        "payment": payment,
        "idempotent_replay": False,
    }
