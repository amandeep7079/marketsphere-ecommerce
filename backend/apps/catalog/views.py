from django.db.models import F, Min, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.catalog.filters import ProductFilter
from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.catalog.serializers import (
    CategorySerializer,
    ProductImageSerializer,
    ProductVariantSerializer,
    PublicProductDetailSerializer,
    PublicProductListSerializer,
    SellerProductSerializer,
)
from apps.inventory.models import Inventory
from apps.users.permissions import HasAdminPermission, IsVerifiedSeller


class CatalogPagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 48


class PublicCategoryListView(generics.ListAPIView):
    """Public hierarchical category & subcategory tree."""

    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        return Category.objects.filter(parent__isnull=True, is_active=True).prefetch_related("children").order_by(
            "sort_order", "name"
        )


class AdminCategoryViewSet(viewsets.ModelViewSet):
    """Admin CRUD for categories and subcategories."""

    queryset = Category.objects.all().order_by("sort_order", "name")
    serializer_class = CategorySerializer
    permission_classes = [HasAdminPermission("catalog.manage")]


class PublicProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Public catalog listing, search, filtering, sorting, and detail view."""

    permission_classes = [permissions.AllowAny]
    pagination_class = CatalogPagination
    filterset_class = ProductFilter
    search_fields = ("title", "brand", "description", "variants__sku")
    ordering_fields = ("min_price", "avg_rating", "created_at", "title")
    ordering = ("-created_at",)
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Product.objects.filter(approval_status=Product.ApprovalStatus.APPROVED, is_active=True)
            .select_related("category", "seller")
            .prefetch_related("images", "variants__inventory")
            .annotate(
                min_price=Min("variants__selling_price"),
                total_available_stock=Coalesce(
                    Sum(F("variants__inventory__stock_on_hand") - F("variants__inventory__stock_reserved")), 0
                ),
            )
            .distinct()
        )

    def get_serializer_class(self):
        if self.action == "retrieve":
            return PublicProductDetailSerializer
        return PublicProductListSerializer

    @action(detail=False, methods=["get"], url_path="suggestions")
    def suggestions(self, request):
        q = (request.query_params.get("q") or "").strip()
        if len(q) < 2:
            return Response([])
        matches = (
            self.get_queryset()
            .filter(Q(title__icontains=q) | Q(brand__icontains=q))
            .values("id", "title", "slug", "brand")[:8]
        )
        return Response(list(matches))

    @action(detail=True, methods=["get"], url_path="related")
    def related(self, request, slug=None):
        product = self.get_object()
        qs = (
            self.get_queryset()
            .filter(category=product.category)
            .exclude(id=product.id)[:6]
        )
        return Response(PublicProductListSerializer(qs, many=True).data)


class SellerProductViewSet(viewsets.ModelViewSet):
    """Tenant-isolated CRUD for verified sellers to manage products, variants, pricing, stock, and images."""

    serializer_class = SellerProductSerializer
    permission_classes = [IsVerifiedSeller]
    search_fields = ("title", "brand", "variants__sku")

    def get_queryset(self):
        return (
            Product.objects.filter(seller=self.request.user.seller_profile)
            .select_related("category")
            .prefetch_related("variants__inventory", "images")
        )

    def perform_create(self, serializer):
        product = serializer.save(seller=self.request.user.seller_profile)
        log_audit_event(
            actor=self.request.user,
            action="PRODUCT_CREATED",
            entity_type="Product",
            entity_id=str(product.id),
            after_state={"title": product.title, "status": product.approval_status},
            request=self.request,
        )

    @action(detail=True, methods=["post"], url_path="variants")
    def add_variant(self, request, pk=None):
        product = self.get_object()
        serializer = ProductVariantSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        stock = serializer.validated_data.pop("stock_on_hand", 0)
        variant = ProductVariant.objects.create(product=product, **serializer.validated_data)
        Inventory.objects.create(variant=variant, stock_on_hand=stock, stock_reserved=0)
        return Response(ProductVariantSerializer(variant).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["patch"], url_path="variants/(?P<variant_id>[^/.]+)")
    def update_variant(self, request, pk=None, variant_id=None):
        product = self.get_object()
        variant = generics.get_object_or_404(ProductVariant, id=variant_id, product=product)
        serializer = ProductVariantSerializer(variant, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        stock = serializer.validated_data.pop("stock_on_hand", None)
        serializer.save()
        if stock is not None:
            inv, _ = Inventory.objects.get_or_create(variant=variant)
            if stock < inv.stock_reserved:
                return Response(
                    {"stock_on_hand": ["Cannot reduce stock below currently reserved quantity."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            inv.stock_on_hand = stock
            inv.save(update_fields=["stock_on_hand", "updated_at"])
        return Response(ProductVariantSerializer(variant).data)

    @action(detail=True, methods=["post"], url_path="images")
    def add_image(self, request, pk=None):
        product = self.get_object()
        serializer = ProductImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get("is_primary"):
            product.images.update(is_primary=False)
        img = ProductImage.objects.create(product=product, **serializer.validated_data)
        return Response(ProductImageSerializer(img).data, status=status.HTTP_201_CREATED)


class AdminProductModerationViewSet(viewsets.ModelViewSet):
    """Admin CRUD and moderation for marketplace products."""

    queryset = Product.objects.select_related("category", "seller").prefetch_related("variants__inventory", "images")
    serializer_class = SellerProductSerializer
    permission_classes = [HasAdminPermission("catalog.moderate")]
    filterset_fields = ("approval_status", "is_active", "category")

    def perform_create(self, serializer):
        from apps.sellers.models import SellerProfile

        seller = SellerProfile.objects.filter(kyc_status=SellerProfile.KycStatus.APPROVED).first()
        if not seller:
            seller = SellerProfile.objects.create(
                user=self.request.user,
                store_name="MarketSphere Official",
                slug="marketsphere-official",
                kyc_status=SellerProfile.KycStatus.APPROVED,
            )
        product = serializer.save(seller=seller, approval_status=Product.ApprovalStatus.APPROVED)
        log_audit_event(
            actor=self.request.user,
            action="ADMIN_PRODUCT_CREATED",
            entity_type="Product",
            entity_id=str(product.id),
            after_state={"title": product.title},
            request=self.request,
        )

    @action(detail=True, methods=["patch"], url_path="moderate")
    def moderate(self, request, pk=None):
        product = self.get_object()
        new_status = request.data.get("approval_status")
        if new_status not in [Product.ApprovalStatus.APPROVED, Product.ApprovalStatus.REJECTED]:
            return Response(
                {"approval_status": ["Must be APPROVED or REJECTED."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        prev = product.approval_status
        product.approval_status = new_status
        product.save(update_fields=["approval_status", "updated_at"])
        log_audit_event(
            actor=request.user,
            action="PRODUCT_MODERATED",
            entity_type="Product",
            entity_id=str(product.id),
            before_state={"approval_status": prev},
            after_state={"approval_status": new_status},
            request=request,
        )
        return Response(SellerProductSerializer(product).data)
