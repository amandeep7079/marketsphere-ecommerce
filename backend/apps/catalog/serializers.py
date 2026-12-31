from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers

from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.inventory.models import Inventory


class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "image_url", "attribute_schema", "sort_order")


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = (
            "id",
            "parent",
            "name",
            "slug",
            "image_url",
            "attribute_schema",
            "is_active",
            "sort_order",
            "children",
        )
        read_only_fields = ("id",)
        extra_kwargs = {"slug": {"required": False}}

    def get_children(self, obj):
        qs = obj.children.filter(is_active=True).order_by("sort_order", "name")
        return SubCategorySerializer(qs, many=True).data

    def validate_parent(self, value):
        if value and self.instance and value.id == self.instance.id:
            raise serializers.ValidationError("A category cannot be its own parent.")
        return value

    def create(self, validated_data):
        if not validated_data.get("slug"):
            validated_data["slug"] = slugify(validated_data["name"])
        return super().create(validated_data)


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ("id", "variant", "image_url", "alt_text", "is_primary", "sort_order")
        read_only_fields = ("id",)
        extra_kwargs = {"slug": {"required": False}}


class ProductVariantSerializer(serializers.ModelSerializer):
    available_stock = serializers.SerializerMethodField()
    stock_on_hand = serializers.IntegerField(write_only=True, min_value=0, required=False, default=0)
    discount_percent = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = (
            "id",
            "sku",
            "attributes",
            "mrp",
            "selling_price",
            "discount_percent",
            "weight_grams",
            "is_active",
            "available_stock",
            "stock_on_hand",
        )
        read_only_fields = ("id",)
        extra_kwargs = {"slug": {"required": False}}

    def get_available_stock(self, obj):
        inv = getattr(obj, "inventory", None)
        return inv.available_stock if inv else 0

    def get_discount_percent(self, obj):
        if obj.mrp and obj.mrp > 0 and obj.mrp > obj.selling_price:
            return int(round(((obj.mrp - obj.selling_price) / obj.mrp) * 100))
        return 0

    def validate(self, attrs):
        mrp = attrs.get("mrp", getattr(self.instance, "mrp", None))
        selling_price = attrs.get("selling_price", getattr(self.instance, "selling_price", None))
        if selling_price is not None and selling_price < 0:
            raise serializers.ValidationError({"selling_price": "Selling price cannot be negative."})
        if mrp is not None and selling_price is not None and mrp < selling_price:
            raise serializers.ValidationError({"mrp": "MRP must be greater than or equal to selling price."})
        return attrs


class PublicProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    seller_name = serializers.CharField(source="seller.store_name", read_only=True)
    primary_image = serializers.SerializerMethodField()
    min_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    mrp = serializers.SerializerMethodField()
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "title",
            "slug",
            "brand",
            "category_name",
            "category_slug",
            "seller_name",
            "primary_image",
            "min_price",
            "mrp",
            "avg_rating",
            "review_count",
            "in_stock",
        )

    def get_primary_image(self, obj):
        images = list(obj.images.all())
        primary = next((img for img in images if img.is_primary), None) or (images[0] if images else None)
        return primary.image_url if primary else None

    def get_mrp(self, obj):
        active_variants = [v for v in obj.variants.all() if v.is_active]
        if not active_variants:
            return None
        cheapest = min(active_variants, key=lambda v: v.selling_price)
        return str(cheapest.mrp)

    def get_in_stock(self, obj):
        total = getattr(obj, "total_available_stock", None)
        if total is not None:
            return total > 0
        return any(getattr(v, "inventory", None) and v.inventory.available_stock > 0 for v in obj.variants.all())


class PublicProductDetailSerializer(serializers.ModelSerializer):
    category = SubCategorySerializer(read_only=True)
    seller_name = serializers.CharField(source="seller.store_name", read_only=True)
    seller_rating = serializers.DecimalField(source="seller.rating_avg", max_digits=3, decimal_places=2, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "title",
            "slug",
            "brand",
            "description",
            "hsn_code",
            "tax_rate",
            "avg_rating",
            "review_count",
            "category",
            "seller_name",
            "seller_rating",
            "variants",
            "images",
            "created_at",
        )


class SellerProductSerializer(serializers.ModelSerializer):
    variants = ProductVariantSerializer(many=True, required=False)
    images = ProductImageSerializer(many=True, required=False)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "category",
            "category_name",
            "title",
            "slug",
            "brand",
            "description",
            "hsn_code",
            "tax_rate",
            "approval_status",
            "is_active",
            "variants",
            "images",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "approval_status", "created_at", "updated_at")
        extra_kwargs = {"slug": {"required": False}}

    @transaction.atomic
    def create(self, validated_data):
        variants_data = validated_data.pop("variants", [])
        images_data = validated_data.pop("images", [])
        if not validated_data.get("slug"):
            base_slug = slugify(validated_data["title"])
            slug = base_slug
            idx = 1
            while Product.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{idx}"
                idx += 1
            validated_data["slug"] = slug

        product = Product.objects.create(**validated_data)
        for v_data in variants_data:
            stock = v_data.pop("stock_on_hand", 0)
            variant = ProductVariant.objects.create(product=product, **v_data)
            Inventory.objects.create(variant=variant, stock_on_hand=stock, stock_reserved=0)

        for idx, img_data in enumerate(images_data):
            if idx == 0 and not any(i.get("is_primary") for i in images_data):
                img_data["is_primary"] = True
            ProductImage.objects.create(product=product, **img_data)

        return product
