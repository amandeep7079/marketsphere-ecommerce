import uuid
from django.conf import settings
from django.db import models


class Coupon(models.Model):
    """Discount coupon supporting platform-wide, category-scoped, or seller-scoped rules."""

    class DiscountType(models.TextChoices):
        PERCENT = "PERCENT", "Percentage"
        FLAT = "FLAT", "Flat Amount"

    class Scope(models.TextChoices):
        PLATFORM = "PLATFORM", "Platform-wide"
        CATEGORY = "CATEGORY", "Category"
        SELLER = "SELLER", "Seller"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=40, unique=True, db_index=True)
    description = models.CharField(max_length=255, blank=True)
    discount_type = models.CharField(max_length=15, choices=DiscountType.choices)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    max_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    min_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.PLATFORM)
    scope_id = models.UUIDField(null=True, blank=True, help_text="Category ID or SellerProfile ID when scoped.")
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    per_user_limit = models.PositiveIntegerField(default=1)
    used_count = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "coupons"
        indexes = [
            models.Index(fields=["code", "is_active", "valid_from", "valid_to"]),
        ]
        constraints = [
            models.CheckConstraint(check=models.Q(discount_value__gt=0), name="coupon_discount_gt_0"),
        ]

    def __str__(self):
        return self.code


class CouponUsage(models.Model):
    """Tracks per-user coupon redemptions against orders."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name="usages")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="coupon_usages")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="coupon_usages")
    used_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "coupon_usages"
        indexes = [
            models.Index(fields=["coupon", "user"]),
        ]
