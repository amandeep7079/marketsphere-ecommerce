from rest_framework import generics, permissions, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cms.models import CMSBanner, SiteSettings
from apps.users.permissions import HasAdminPermission


class CMSBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CMSBanner
        fields = ("id", "title", "subtitle", "image_url", "cta_text", "cta_link", "sort_order", "is_active")


class SiteSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteSettings
        fields = (
            "id",
            "site_name",
            "tagline",
            "announcement_text",
            "announcement_active",
            "header_links",
            "footer_about",
            "footer_columns",
            "support_email",
            "support_phone",
            "copyright_text",
            "updated_at",
        )
        read_only_fields = ("id", "updated_at")


class PublicBannerListView(generics.ListAPIView):
    serializer_class = CMSBannerSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        return CMSBanner.objects.filter(is_active=True)


class AdminBannerViewSet(viewsets.ModelViewSet):
    queryset = CMSBanner.objects.all()
    serializer_class = CMSBannerSerializer
    permission_classes = [HasAdminPermission("cms.manage")]


def _get_site_settings() -> SiteSettings:
    obj = SiteSettings.objects.first()
    if not obj:
        obj = SiteSettings.objects.create()
    return obj


class PublicSiteSettingsView(APIView):
    """Public read-only endpoint returning Header & Footer configuration."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(SiteSettingsSerializer(_get_site_settings()).data)


class AdminSiteSettingsView(APIView):
    """Admin endpoint to manage Header & Footer settings."""

    permission_classes = [HasAdminPermission("cms.manage")]

    def get(self, request):
        return Response(SiteSettingsSerializer(_get_site_settings()).data)

    def patch(self, request):
        obj = _get_site_settings()
        serializer = SiteSettingsSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
