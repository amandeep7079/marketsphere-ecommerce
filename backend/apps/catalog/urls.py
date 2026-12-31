from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.catalog.views import (
    AdminCategoryViewSet,
    AdminProductModerationViewSet,
    PublicCategoryListView,
    PublicProductViewSet,
    SellerProductViewSet,
)

router = DefaultRouter()
router.register("products", PublicProductViewSet, basename="public-product")
router.register("seller/products", SellerProductViewSet, basename="seller-product")
router.register("admin/categories", AdminCategoryViewSet, basename="admin-category")
router.register("admin/products", AdminProductModerationViewSet, basename="admin-product")

urlpatterns = [
    path("categories/", PublicCategoryListView.as_view(), name="public-category-list"),
    path("", include(router.urls)),
]
