from decimal import Decimal
import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.promotions.models import Coupon
from apps.sellers.models import SellerProfile
from apps.users.models import User


@pytest.mark.django_db
class TestShoppingCartModule:
    def setup_method(self):
        self.client = APIClient()
        self.customer = User.objects.create_user(
            email="buyer@example.com", password="Password123!", full_name="Buyer", role=User.Role.CUSTOMER
        )
        self.other_customer = User.objects.create_user(
            email="other@example.com", password="Password123!", full_name="Other", role=User.Role.CUSTOMER
        )

        s1_user = User.objects.create_user(email="s1@example.com", password="Password123!", full_name="S1", role=User.Role.SELLER)
        s2_user = User.objects.create_user(email="s2@example.com", password="Password123!", full_name="S2", role=User.Role.SELLER)
        self.seller1 = SellerProfile.objects.create(
            user=s1_user, store_name="Store One", slug="store-one", kyc_status=SellerProfile.KycStatus.APPROVED
        )
        self.seller2 = SellerProfile.objects.create(
            user=s2_user, store_name="Store Two", slug="store-two", kyc_status=SellerProfile.KycStatus.APPROVED
        )

        self.cat = Category.objects.create(name="Electronics", slug="electronics")

        p1 = Product.objects.create(
            seller=self.seller1,
            category=self.cat,
            title="Wireless Mouse",
            slug="wireless-mouse",
            description="Mouse",
            tax_rate=Decimal("18.00"),
            approval_status=Product.ApprovalStatus.APPROVED,
        )
        self.v1 = ProductVariant.objects.create(
            product=p1, sku="MOU-1", mrp=Decimal("500.00"), selling_price=Decimal("300.00")
        )
        self.inv1 = Inventory.objects.create(variant=self.v1, stock_on_hand=3, stock_reserved=0)

        p2 = Product.objects.create(
            seller=self.seller2,
            category=self.cat,
            title="Mechanical Keyboard",
            slug="mech-keyboard",
            description="Keyboard",
            tax_rate=Decimal("18.00"),
            approval_status=Product.ApprovalStatus.APPROVED,
        )
        self.v2 = ProductVariant.objects.create(
            product=p2, sku="KEY-1", mrp=Decimal("1500.00"), selling_price=Decimal("1000.00")
        )
        self.inv2 = Inventory.objects.create(variant=self.v2, stock_on_hand=10, stock_reserved=0)

        self.coupon = Coupon.objects.create(
            code="SAVE10",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("10.00"),
            max_discount=Decimal("200.00"),
            min_order_amount=Decimal("500.00"),
            valid_from=timezone.now() - timezone.timedelta(days=1),
            valid_to=timezone.now() + timezone.timedelta(days=7),
        )

    def test_add_update_remove_and_stock_validation(self):
        self.client.force_authenticate(user=self.customer)

        # Add 2 units (stock=3)
        res = self.client.post("/api/v1/cart/items/", {"variant_id": str(self.v1.id), "quantity": 2}, format="json")
        assert res.status_code == status.HTTP_200_OK
        assert res.data["item_count"] == 2
        item_id = res.data["seller_groups"][0]["items"][0]["id"]

        # Exceeding available stock fails
        over_res = self.client.post("/api/v1/cart/items/", {"variant_id": str(self.v1.id), "quantity": 2}, format="json")
        assert over_res.status_code == status.HTTP_400_BAD_REQUEST

        # Update quantity to 3 succeeds, 4 fails
        assert (
            self.client.patch(f"/api/v1/cart/items/{item_id}/", {"quantity": 3}, format="json").status_code
            == status.HTTP_200_OK
        )
        assert (
            self.client.patch(f"/api/v1/cart/items/{item_id}/", {"quantity": 4}, format="json").status_code
            == status.HTTP_400_BAD_REQUEST
        )

        # Remove item
        del_res = self.client.delete(f"/api/v1/cart/items/{item_id}/")
        assert del_res.status_code == status.HTTP_200_OK
        assert del_res.data["item_count"] == 0

    def test_backend_totals_shipping_tax_coupon_and_persistence(self):
        self.client.force_authenticate(user=self.customer)
        # Seller 1: 300.00 (< 499 -> 49.00 shipping)
        self.client.post("/api/v1/cart/items/", {"variant_id": str(self.v1.id), "quantity": 1}, format="json")
        # Seller 2: 1000.00 (>= 499 -> 0.00 shipping)
        self.client.post("/api/v1/cart/items/", {"variant_id": str(self.v2.id), "quantity": 1}, format="json")

        # Apply SAVE10 (10% of 1300 = 130.00)
        coupon_res = self.client.post("/api/v1/cart/apply-coupon/", {"code": "save10"}, format="json")
        assert coupon_res.status_code == status.HTTP_200_OK
        summary = coupon_res.data["summary"]

        assert Decimal(summary["subtotal"]) == Decimal("1300.00")
        assert Decimal(summary["coupon_discount"]) == Decimal("130.00")
        assert Decimal(summary["shipping_total"]) == Decimal("49.00")
        # Taxable = 1300 - 130 = 1170 -> 18% GST = 210.60
        assert Decimal(summary["tax_total"]) == Decimal("210.60")
        # Grand total = 1300 - 130 + 49 + 210.60 = 1429.60
        assert Decimal(summary["grand_total"]) == Decimal("1429.60")

        # Persistence for logged-in customer across fresh GET
        persisted = self.client.get("/api/v1/cart/")
        assert persisted.data["item_count"] == 2

        # Other customer has an empty isolated cart
        self.client.force_authenticate(user=self.other_customer)
        assert self.client.get("/api/v1/cart/").data["item_count"] == 0
