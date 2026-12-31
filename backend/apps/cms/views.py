from rest_framework import generics, permissions, serializers, viewsets
from apps.cms.models import CMSBanner
from apps.users.permissions import HasAdminPermission


class CMSBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CMSBanner
        fields = ("id", "title", "subtitle", "image_url", "cta_text", "cta_link", "sort_order", "is_active")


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
