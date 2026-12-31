import uuid
from django.db import models


class CMSBanner(models.Model):
    """Promotional homepage banners and sliders managed by Admin."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=150)
    subtitle = models.CharField(max_length=255, blank=True)
    image_url = models.URLField(max_length=500, blank=True)
    cta_text = models.CharField(max_length=50, default="Shop Now")
    cta_link = models.CharField(max_length=255, default="/products")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cms_banners"
        ordering = ["sort_order", "-created_at"]
