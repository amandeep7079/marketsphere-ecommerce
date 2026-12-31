from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone

from apps.catalog.models import Product
from apps.promotions.models import Coupon, CouponUsage

TWO_PLACES = Decimal("0.01")
FREE_SHIPPING_THRESHOLD = Decimal("499.00")
STANDARD_SHIPPING_FEE = Decimal("49.00")


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def validate_coupon_for_cart(coupon: Coupon, user, items_data: list) -> tuple[bool, str, Decimal]:
    """
    Validate a coupon against the user and eligible cart items.
    Returns (is_valid, error_message, discount_amount).
    """
    now = timezone.now()
    if not coupon.is_active or not (coupon.valid_from <= now <= coupon.valid_to):
        return False, "Coupon is expired or inactive.", Decimal("0.00")

    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        return False, "Coupon usage limit has been reached.", Decimal("0.00")

    if user and getattr(user, "is_authenticated", False):
        user_uses = CouponUsage.objects.filter(coupon=coupon, user=user).count()
        if user_uses >= coupon.per_user_limit:
            return False, "You have already reached the usage limit for this coupon.", Decimal("0.00")

    eligible_subtotal = Decimal("0.00")
    for item in items_data:
        if coupon.scope == Coupon.Scope.PLATFORM:
            eligible_subtotal += item["line_subtotal"]
        elif coupon.scope == Coupon.Scope.CATEGORY and str(item["category_id"]) == str(coupon.scope_id):
            eligible_subtotal += item["line_subtotal"]
        elif coupon.scope == Coupon.Scope.SELLER and str(item["seller_id"]) == str(coupon.scope_id):
            eligible_subtotal += item["line_subtotal"]

    if eligible_subtotal <= Decimal("0.00"):
        return False, "Coupon does not apply to any items in your cart.", Decimal("0.00")

    total_subtotal = sum((i["line_subtotal"] for i in items_data), Decimal("0.00"))
    if total_subtotal < coupon.min_order_amount:
        return False, f"Minimum order amount of ₹{coupon.min_order_amount} required.", Decimal("0.00")

    if coupon.discount_type == Coupon.DiscountType.PERCENT:
        discount = (eligible_subtotal * coupon.discount_value) / Decimal("100")
        if coupon.max_discount is not None:
            discount = min(discount, coupon.max_discount)
    else:
        discount = min(coupon.discount_value, eligible_subtotal)

    return True, "", _round_money(discount)


def calculate_cart_summary(cart) -> dict:
    """
    Authoritative server-side calculation of cart item availability,
    seller grouping, subtotal, coupon discount, shipping, tax, and grand total.
    """
    cart_items = list(
        cart.items.select_related(
            "variant__product__seller",
            "variant__product__category",
            "variant__inventory",
        ).prefetch_related("variant__product__images")
    )

    items_data = []
    has_unavailable_items = False

    for ci in cart_items:
        variant = ci.variant
        product = variant.product
        inv = getattr(variant, "inventory", None)
        available_stock = inv.available_stock if inv else 0

        availability_error = None
        is_available = True
        if product.approval_status != Product.ApprovalStatus.APPROVED or not product.is_active or not variant.is_active:
            is_available = False
            availability_error = "Product is no longer available."
        elif available_stock <= 0:
            is_available = False
            availability_error = "Out of stock."
        elif ci.quantity > available_stock:
            is_available = False
            availability_error = f"Only {available_stock} unit(s) available."

        if not is_available:
            has_unavailable_items = True

        unit_price = variant.selling_price
        line_subtotal = _round_money(unit_price * ci.quantity)
        line_mrp = _round_money(variant.mrp * ci.quantity)
        primary_img = product.images.filter(is_primary=True).first() or product.images.first()

        items_data.append(
            {
                "id": str(ci.id),
                "variant_id": str(variant.id),
                "product_id": str(product.id),
                "product_slug": product.slug,
                "title": product.title,
                "sku": variant.sku,
                "attributes": variant.attributes,
                "image_url": primary_img.image_url if primary_img else None,
                "seller_id": str(product.seller_id),
                "seller_name": product.seller.store_name,
                "category_id": str(product.category_id),
                "tax_rate": product.tax_rate,
                "quantity": ci.quantity,
                "mrp": variant.mrp,
                "unit_price": unit_price,
                "line_mrp": line_mrp,
                "line_subtotal": line_subtotal,
                "available_stock": available_stock,
                "is_available": is_available,
                "availability_error": availability_error,
            }
        )

    subtotal = _round_money(sum((i["line_subtotal"] for i in items_data), Decimal("0.00")))
    mrp_total = _round_money(sum((i["line_mrp"] for i in items_data), Decimal("0.00")))
    product_discount = _round_money(max(Decimal("0.00"), mrp_total - subtotal))

    coupon_discount = Decimal("0.00")
    coupon_info = None
    coupon_error = None
    if cart.coupon and items_data:
        valid, err, discount = validate_coupon_for_cart(cart.coupon, cart.user, items_data)
        if valid:
            coupon_discount = discount
            coupon_info = {"code": cart.coupon.code, "discount_amount": str(coupon_discount)}
        else:
            coupon_error = err

    # Allocate coupon discount proportionally across items for accurate per-item tax
    tax_total = Decimal("0.00")
    seller_subtotals = defaultdict(Decimal)
    seller_names = {}
    seller_items = defaultdict(list)

    for item in items_data:
        item_discount = Decimal("0.00")
        if subtotal > Decimal("0.00") and coupon_discount > Decimal("0.00"):
            item_discount = _round_money((item["line_subtotal"] / subtotal) * coupon_discount)
        taxable_amount = max(Decimal("0.00"), item["line_subtotal"] - item_discount)
        item_tax = _round_money((taxable_amount * item["tax_rate"]) / Decimal("100"))
        tax_total += item_tax

        sid = item["seller_id"]
        seller_subtotals[sid] += item["line_subtotal"]
        seller_names[sid] = item["seller_name"]
        seller_items[sid].append(
            {
                **{k: (str(v) if isinstance(v, Decimal) else v) for k, v in item.items()},
                "tax_amount": str(item_tax),
            }
        )

    tax_total = _round_money(tax_total)

    # Shipping per seller suborder
    shipping_total = Decimal("0.00")
    seller_groups = []
    for sid, s_sub in seller_subtotals.items():
        s_shipping = Decimal("0.00") if s_sub >= FREE_SHIPPING_THRESHOLD else STANDARD_SHIPPING_FEE
        shipping_total += s_shipping
        seller_groups.append(
            {
                "seller_id": sid,
                "seller_name": seller_names[sid],
                "subtotal": str(_round_money(s_sub)),
                "shipping_fee": str(s_shipping),
                "free_shipping_threshold": str(FREE_SHIPPING_THRESHOLD),
                "items": seller_items[sid],
            }
        )

    shipping_total = _round_money(shipping_total)
    grand_total = _round_money(max(Decimal("0.00"), subtotal - coupon_discount + shipping_total + tax_total))

    return {
        "id": str(cart.id),
        "item_count": sum(i["quantity"] for i in items_data),
        "has_unavailable_items": has_unavailable_items,
        "seller_groups": seller_groups,
        "coupon": coupon_info,
        "coupon_error": coupon_error,
        "summary": {
            "mrp_total": str(mrp_total),
            "product_discount": str(product_discount),
            "subtotal": str(subtotal),
            "coupon_discount": str(coupon_discount),
            "shipping_total": str(shipping_total),
            "tax_total": str(tax_total),
            "grand_total": str(grand_total),
            "total_savings": str(_round_money(product_discount + coupon_discount)),
        },
    }
