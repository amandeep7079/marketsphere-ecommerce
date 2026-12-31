from decimal import Decimal
import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.cms.models import CMSBanner
from apps.inventory.models import Inventory
from apps.notifications.models import Notification
from apps.orders.models import Order, OrderItem, SubOrder
from apps.sellers.models import SellerProfile
from apps.users.models import User


@pytest.mark.django_db
class TestPhaseAStorefrontFeatures:
    def setup_method(self):
        self.client = APIClient()
        self.customer = User.objects.create_user(
            email="buyer@example.com", password="Password123!", full_name="Buyer", role=User.Role.CUSTOMER
        )
        s_user = User.objects.create_user(
            email="seller@example.com", password="Password123!", full_name="Seller", role=User.Role.SELLER
        )
        self.seller = SellerProfile.objects.create(
            user=s_user, store_name="DemoStore", slug="demostore", kyc_status=SellerProfile.KycStatus.APPROVED
        )
        self.cat = Category.objects.create(name="Audio", slug="audio")
        self.p1 = Product.objects.create(
            seller=self.seller, category=self.cat, title="Studio Headphones", slug="studio-headphones", brand="SoundPro", description="HiFi", approval_status="APPROVED"
        )
        self.v1 = ProductVariant.objects.create(product=self.p1, sku="SH-1", mrp=Decimal("5000"), selling_price=Decimal("3500"))
        Inventory.objects.create(variant=self.v1, stock_on_hand=10)

        self.p2 = Product.objects.create(
            seller=self.seller, category=self.cat, title="Studio Earbuds", slug="studio-earbuds", brand="SoundPro", description="TWS", approval_status="APPROVED"
        )
        self.v2 = ProductVariant.objects.create(product=self.p2, sku="SE-1", mrp=Decimal("2000"), selling_price=Decimal("1500"))
        Inventory.objects.create(variant=self.v2, stock_on_hand=10)

    def test_search_suggestions_and_related_products(self):
        sugg = self.client.get("/api/v1/products/suggestions/?q=Studio")
        assert sugg.status_code == status.HTTP_200_OK
        assert len(sugg.data) == 2

        rel = self.client.get(f"/api/v1/products/{self.p1.slug}/related/")
        assert rel.status_code == status.HTTP_200_OK
        assert len(rel.data) == 1
        assert rel.data[0]["slug"] == self.p2.slug

    def test_wishlist_crud(self):
        self.client.force_authenticate(user=self.customer)
        assert self.client.post("/api/v1/wishlist/", {"product_id": str(self.p1.id)}, format="json").status_code == status.HTTP_201_CREATED
        assert len(self.client.get("/api/v1/wishlist/").data) == 1
        assert self.client.delete(f"/api/v1/wishlist/{self.p1.id}/").status_code == status.HTTP_204_NO_CONTENT
        assert len(self.client.get("/api/v1/wishlist/").data) == 0

    def test_verified_review_updates_product_rating_and_blocks_duplicate(self):
        order = Order.objects.create(
            order_number="ORD-REV-1",
            user=self.customer,
            shipping_address_snapshot={"city": "BLR"},
            subtotal=Decimal("3500"),
            grand_total=Decimal("3500"),
            payment_method=Order.PaymentMethod.COD,
            idempotency_key="idem-rev-1",
        )
        sub = SubOrder.objects.create(
            sub_order_number="ORD-REV-1-S1", order=order, seller=self.seller, status=SubOrder.Status.DELIVERED, subtotal=Decimal("3500")
        )
        OrderItem.objects.create(
            sub_order=sub, variant=self.v1, product_snapshot={"title": "Studio Headphones"}, quantity=1, unit_price=Decimal("3500"), line_total=Decimal("3500")
        )

        self.client.force_authenticate(user=self.customer)
        res = self.client.post(
            f"/api/v1/products/{self.p1.slug}/reviews/",
            {"rating": 5, "title": "Great sound", "comment": "Love it"},
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        assert res.data["is_verified_purchase"] is True

        self.p1.refresh_from_db()
        assert self.p1.avg_rating == Decimal("5.00")
        assert self.p1.review_count == 1

        # Duplicate review blocked
        dup = self.client.post(f"/api/v1/products/{self.p1.slug}/reviews/", {"rating": 4}, format="json")
        assert dup.status_code == status.HTTP_400_BAD_REQUEST

    def test_invoice_notifications_and_cms_banners(self):
        order = Order.objects.create(
            order_number="ORD-INV-1",
            user=self.customer,
            shipping_address_snapshot={"city": "BLR"},
            subtotal=Decimal("3500"),
            grand_total=Decimal("3500"),
            payment_method=Order.PaymentMethod.COD,
            idempotency_key="idem-inv-1",
        )
        self.client.force_authenticate(user=self.customer)
        inv = self.client.get(f"/api/v1/orders/{order.order_number}/invoice/")
        assert inv.status_code == status.HTTP_200_OK
        assert inv.data["invoice_number"] == "INV-ORD-INV-1"

        notif = Notification.objects.create(user=self.customer, title="Order Placed", body="Thanks!")
        assert self.client.patch(f"/api/v1/notifications/{notif.id}/read/").data["is_read"] is True

        CMSBanner.objects.create(title="Festive Sale", is_active=True)
        assert len(self.client.get("/api/v1/cms/banners/").data) == 1
