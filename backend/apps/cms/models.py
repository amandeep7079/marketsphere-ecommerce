import uuid
from django.db import models


def default_header_links():
    return [
        {"label": "All Products", "url": "/products"},
        {"label": "Electronics", "url": "/c/electronics"},
        {"label": "Smartphones", "url": "/c/smartphones"},
        {"label": "Laptops", "url": "/c/laptops"},
        {"label": "Fashion", "url": "/c/fashion"},
        {"label": "Footwear", "url": "/c/footwear"},
        {"label": "Home & Kitchen", "url": "/c/home-kitchen"},
    ]


def default_footer_columns():
    return [
        {
            "title": "Shop",
            "links": [
                {"label": "All Products", "url": "/products"},
                {"label": "Electronics", "url": "/c/electronics"},
                {"label": "Fashion", "url": "/c/fashion"},
                {"label": "Home & Kitchen", "url": "/c/home-kitchen"},
            ],
        },
        {
            "title": "Customer Care",
            "links": [
                {"label": "My Account", "url": "/account/profile"},
                {"label": "My Orders", "url": "/account/orders"},
                {"label": "Wishlist", "url": "/account/wishlist"},
                {"label": "Shopping Cart", "url": "/cart"},
            ],
        },
    ]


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


class SiteSettings(models.Model):
    """Admin-manageable header, announcement bar, and footer configuration."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    site_name = models.CharField(max_length=80, default="MarketSphere")
    tagline = models.CharField(max_length=120, default="Smart Online Shopping")
    announcement_text = models.CharField(
        max_length=255,
        default="Free delivery on orders above ₹499 • Use code WELCOME10 for 10% off!",
    )
    announcement_active = models.BooleanField(default=True)
    header_links = models.JSONField(default=default_header_links)
    footer_about = models.TextField(
        default="MarketSphere brings curated electronics, fashion, and home essentials with fast delivery, easy returns, and secure Razorpay & COD payments."
    )
    footer_columns = models.JSONField(default=default_footer_columns)
    support_email = models.EmailField(default="support@marketsphere.local")
    support_phone = models.CharField(max_length=30, default="+91 98765 43210")
    copyright_text = models.CharField(
        max_length=180,
        default="© 2026 MarketSphere Online Store. All rights reserved.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cms_site_settings"
