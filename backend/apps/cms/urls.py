from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.cms.views import (
    AdminBannerViewSet,
    AdminSiteSettingsView,
    PublicBannerListView,
    PublicSiteSettingsView,
)

router = DefaultRouter()
router.register("admin/cms/banners", AdminBannerViewSet, basename="admin-banner")

urlpatterns = [
    path("cms/banners/", PublicBannerListView.as_view(), name="public-banner-list"),
    path("cms/site-settings/", PublicSiteSettingsView.as_view(), name="public-site-settings"),
    path("admin/cms/site-settings/", AdminSiteSettingsView.as_view(), name="admin-site-settings"),
    path("", include(router.urls)),
]
