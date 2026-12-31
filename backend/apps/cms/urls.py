from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.cms.views import AdminBannerViewSet, PublicBannerListView

router = DefaultRouter()
router.register("admin/cms/banners", AdminBannerViewSet, basename="admin-banner")

urlpatterns = [
    path("cms/banners/", PublicBannerListView.as_view(), name="public-banner-list"),
    path("", include(router.urls)),
]
