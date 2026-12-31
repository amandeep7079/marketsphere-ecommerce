from rest_framework import serializers, viewsets
from apps.promotions.models import Coupon
from apps.users.permissions import HasAdminPermission


class AdminCouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = (
            "id",
            "code",
            "description",
            "discount_type",
            "discount_value",
            "max_discount",
            "min_order_amount",
            "usage_limit",
            "used_count",
            "valid_from",
            "valid_to",
            "is_active",
        )
        read_only_fields = ("id", "used_count")


class AdminCouponViewSet(viewsets.ModelViewSet):
    """Admin CRUD for promotional coupons."""

    queryset = Coupon.objects.all().order_by("-created_at")
    serializer_class = AdminCouponSerializer
    permission_classes = [HasAdminPermission("commissions.manage")]
