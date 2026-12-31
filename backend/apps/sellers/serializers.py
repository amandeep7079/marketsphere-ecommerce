from decimal import Decimal
from django.utils import timezone
from rest_framework import serializers

from apps.catalog.models import ProductVariant
from apps.inventory.models import Inventory
from apps.orders.models import ReturnRequest, Shipment, SubOrder
from apps.sellers.models import CommissionRule, SellerDocument, SellerProfile, SellerSettlement, TransactionLedger


class SellerDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerDocument
        fields = ("id", "doc_type", "file_url", "status", "created_at")
        read_only_fields = ("id", "status", "created_at")


class SellerProfileSerializer(serializers.ModelSerializer):
    documents = SellerDocumentSerializer(many=True, read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = SellerProfile
        fields = (
            "id",
            "user_email",
            "store_name",
            "slug",
            "description",
            "gstin",
            "pan",
            "ifsc_code",
            "kyc_status",
            "rejection_reason",
            "verified_at",
            "rating_avg",
            "is_cod_enabled",
            "documents",
            "created_at",
        )
        read_only_fields = ("id", "kyc_status", "rejection_reason", "verified_at", "rating_avg", "created_at")


class SellerOnboardingSerializer(serializers.ModelSerializer):
    bank_account_number = serializers.CharField(write_only=True, required=False, allow_blank=True)
    documents = SellerDocumentSerializer(many=True, required=False)

    class Meta:
        model = SellerProfile
        fields = (
            "store_name",
            "slug",
            "description",
            "gstin",
            "pan",
            "bank_account_number",
            "ifsc_code",
            "is_cod_enabled",
            "documents",
        )
        extra_kwargs = {"slug": {"required": False}}

    def create(self, validated_data):
        from django.utils.text import slugify

        docs = validated_data.pop("documents", [])
        bank_acc = validated_data.pop("bank_account_number", "")
        if not validated_data.get("slug"):
            validated_data["slug"] = slugify(validated_data["store_name"])
        if bank_acc:
            validated_data["bank_account_encrypted"] = f"enc:{bank_acc[-4:].rjust(len(bank_acc), '*')}"

        profile = SellerProfile.objects.create(**validated_data)
        for doc in docs:
            SellerDocument.objects.create(seller=profile, **doc)
        return profile


class SellerInventorySerializer(serializers.ModelSerializer):
    variant_id = serializers.UUIDField(source="variant.id", read_only=True)
    sku = serializers.CharField(source="variant.sku", read_only=True)
    product_title = serializers.CharField(source="variant.product.title", read_only=True)
    available_stock = serializers.IntegerField(read_only=True)

    class Meta:
        model = Inventory
        fields = (
            "id",
            "variant_id",
            "sku",
            "product_title",
            "stock_on_hand",
            "stock_reserved",
            "available_stock",
            "low_stock_threshold",
            "updated_at",
        )
        read_only_fields = ("id", "stock_reserved", "updated_at")


class SellerSubOrderTransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SubOrder.Status.choices)
    carrier_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    tracking_number = serializers.CharField(max_length=120, required=False, allow_blank=True)


class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = ("id", "carrier_name", "tracking_number", "label_url", "status", "shipped_at", "delivered_at")


class ReturnRequestSerializer(serializers.ModelSerializer):
    sub_order_number = serializers.CharField(source="sub_order.sub_order_number", read_only=True)
    customer_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = ReturnRequest
        fields = (
            "id",
            "sub_order",
            "sub_order_number",
            "order_item",
            "customer_email",
            "reason",
            "description",
            "status",
            "created_at",
        )
        read_only_fields = ("id", "sub_order", "order_item", "reason", "description", "created_at")


class CommissionRuleSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    seller_name = serializers.CharField(source="seller.store_name", read_only=True, default=None)

    class Meta:
        model = CommissionRule
        fields = (
            "id",
            "category",
            "category_name",
            "seller",
            "seller_name",
            "rate_percent",
            "effective_from",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class SellerSettlementSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerSettlement
        fields = (
            "id",
            "period_start",
            "period_end",
            "gross_amount",
            "commission_total",
            "refund_deductions",
            "net_payout",
            "status",
            "utr_reference",
            "created_at",
        )


class TransactionLedgerSerializer(serializers.ModelSerializer):
    sub_order_number = serializers.CharField(source="sub_order.sub_order_number", read_only=True, default=None)

    class Meta:
        model = TransactionLedger
        fields = ("id", "sub_order_number", "entry_type", "amount", "balance_after", "created_at")


def resolve_commission_rate(seller: SellerProfile, sub_order: SubOrder) -> Decimal:
    """Resolve applicable commission rate: seller-specific -> category-specific -> default 10%."""
    now = timezone.now()
    seller_rule = (
        CommissionRule.objects.filter(seller=seller, is_active=True, effective_from__lte=now)
        .order_by("-effective_from")
        .first()
    )
    if seller_rule:
        return seller_rule.rate_percent

    first_item = sub_order.items.select_related("variant__product__category").first()
    if first_item:
        cat_rule = (
            CommissionRule.objects.filter(
                category=first_item.variant.product.category, seller__isnull=True, is_active=True, effective_from__lte=now
            )
            .order_by("-effective_from")
            .first()
        )
        if cat_rule:
            return cat_rule.rate_percent

    return Decimal("10.00")
