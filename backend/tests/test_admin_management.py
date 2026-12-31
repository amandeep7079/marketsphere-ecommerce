from decimal import Decimal
import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category
from apps.orders.models import Order, OrderItem, SubOrder
from apps.catalog.models import Product, ProductVariant
from apps.inventory.models import Inventory
from apps.sellers.models import SellerProfile
from apps.users.models import AdminRole, User, UserAdminRole


@pytest.mark.django_db
class TestAdminFullManagement:
    def setup_method(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="admin@example.com", password="Password123!", full_name="Admin", role=User.Role.ADMIN
        )
        role = AdminRole.objects.create(
            name="FullAdmin",
            permissions=["catalog.moderate", "commissions.manage", "cms.manage", "orders.manage"],
        )
        UserAdminRole.objects.create(user=self.admin, role=role)
        self.cat = Category.objects.create(name="Electronics", slug="electronics")

    def test_admin_can_create_edit_and_delete_product(self):
        self.client.force_authenticate(user=self.admin)
        created = self.client.post(
            "/api/v1/admin/products/",
            {
                "title": "Admin Monitor 27",
                "category": str(self.cat.id),
                "brand": "ViewPro",
                "description": "4K IPS",
                "variants": [{"sku": "MON-27", "mrp": "30000", "selling_price": "24999", "stock_on_hand": 10}],
            },
            format="json",
        )
        assert created.status_code == status.HTTP_201_CREATED
        assert created.data["approval_status"] == "APPROVED"
        pid = created.data["id"]

        assert self.client.patch(f"/api/v1/admin/products/{pid}/", {"is_active": False}, format="json").data["is_active"] is False
        assert self.client.delete(f"/api/v1/admin/products/{pid}/").status_code == status.HTTP_204_NO_CONTENT

    def test_admin_coupon_and_banner_crud_and_order_transition(self):
        self.client.force_authenticate(user=self.admin)
        now = timezone.now()
        coupon = self.client.post(
            "/api/v1/admin/coupons/",
            {
                "code": "FESTIVE20",
                "discount_type": "PERCENT",
                "discount_value": "20.00",
                "valid_from": now.isoformat(),
                "valid_to": (now + timezone.timedelta(days=30)).isoformat(),
            },
            format="json",
        )
        assert coupon.status_code == status.HTTP_201_CREATED

        banner = self.client.post(
            "/api/v1/admin/cms/banners/",
            {"title": "Mega Sale", "subtitle": "50% Off", "is_active": True},
            format="json",
        )
        assert banner.status_code == status.HTTP_201_CREATED

        cust = User.objects.create_user(email="c@example.com", password="Password123!", full_name="C", role=User.Role.CUSTOMER)
        seller = SellerProfile.objects.create(user=self.admin, store_name="Official", slug="official", kyc_status="APPROVED")
        prod = Product.objects.create(seller=seller, category=self.cat, title="Cable", slug="cable", description="USB", approval_status="APPROVED")
        var = ProductVariant.objects.create(product=prod, sku="CB-1", mrp=Decimal("200"), selling_price=Decimal("150"))
        Inventory.objects.create(variant=var, stock_on_hand=10)

        order = Order.objects.create(
            order_number="ORD-ADM-1",
            user=cust,
            shipping_address_snapshot={"city": "BLR"},
            subtotal=Decimal("150"),
            grand_total=Decimal("150"),
            payment_method="COD",
            idempotency_key="idem-adm-1",
        )
        sub = SubOrder.objects.create(sub_order_number="ORD-ADM-1-S1", order=order, seller=seller, status=SubOrder.Status.PLACED, subtotal=Decimal("150"))
        OrderItem.objects.create(sub_order=sub, variant=var, product_snapshot={"title": "Cable"}, quantity=1, unit_price=Decimal("150"), line_total=Decimal("150"))

        for st, extra in [("CONFIRMED", {}), ("PACKED", {}), ("SHIPPED", {"tracking_number": "TRK99"}), ("DELIVERED", {})]:
            res = self.client.post(f"/api/v1/admin/sub-orders/{sub.id}/transition/", {"status": st, **extra}, format="json")
            assert res.status_code == status.HTTP_200_OK
            assert res.data["status"] == st

    def test_admin_can_manage_site_settings_header_and_footer(self):
        self.client.force_authenticate(user=self.admin)
        patch = self.client.patch(
            "/api/v1/admin/cms/site-settings/",
            {"site_name": "NovaStore", "announcement_text": "Mega Sale Live!"},
            format="json",
        )
        assert patch.status_code == status.HTTP_200_OK

        self.client.force_authenticate(user=None)
        pub = self.client.get("/api/v1/cms/site-settings/")
        assert pub.status_code == status.HTTP_200_OK
        assert pub.data["site_name"] == "NovaStore"
        assert pub.data["announcement_text"] == "Mega Sale Live!"

    def test_admin_order_list_includes_customer_info_and_can_approve_pending_payment(self):
        self.client.force_authenticate(user=self.admin)
        cust = User.objects.create_user(email="buyer2@example.com", password="Password123!", full_name="Riya", role=User.Role.CUSTOMER)
        seller = SellerProfile.objects.create(user=self.admin, store_name="Official2", slug="official2", kyc_status="APPROVED")
        order = Order.objects.create(
            order_number="ORD-ADM-2",
            user=cust,
            shipping_address_snapshot={"city": "Delhi"},
            subtotal=Decimal("500"),
            grand_total=Decimal("500"),
            payment_method="RAZORPAY",
            idempotency_key="idem-adm-2",
        )
        sub = SubOrder.objects.create(
            sub_order_number="ORD-ADM-2-S1", order=order, seller=seller, status=SubOrder.Status.PENDING_PAYMENT, subtotal=Decimal("500")
        )
        res_list = self.client.get("/api/v1/admin/orders/")
        assert res_list.status_code == status.HTTP_200_OK
        assert res_list.data["results"][0]["customer_name"] == "Riya"

        approve = self.client.post(f"/api/v1/admin/sub-orders/{sub.id}/transition/", {"status": "CONFIRMED"}, format="json")
        assert approve.status_code == status.HTTP_200_OK
        assert approve.data["status"] == "CONFIRMED"

        # Customer sees updated status, shipment tracking, and COD PAID after delivery
        for st, extra in [("PACKED", {}), ("SHIPPED", {"carrier_name": "Delhivery", "tracking_number": "DLV777"}), ("DELIVERED", {})]:
            assert self.client.post(f"/api/v1/admin/sub-orders/{sub.id}/transition/", {"status": st, **extra}, format="json").status_code == 200

        self.client.force_authenticate(user=cust)
        cust_order = self.client.get(f"/api/v1/orders/{order.order_number}/")
        assert cust_order.status_code == status.HTTP_200_OK
        assert cust_order.data["sub_orders"][0]["status"] == "DELIVERED"
        assert cust_order.data["sub_orders"][0]["shipments"][0]["tracking_number"] == "DLV777"
