from decimal import Decimal
import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.inventory.models import Inventory
from apps.orders.models import Order, OrderItem, SubOrder
from apps.payments.models import Payment
from apps.sellers.models import SellerProfile
from apps.users.models import AdminRole, User, UserAdminRole


@pytest.mark.django_db
class TestEndToEndAudit:
    def setup_method(self):
        self.client = APIClient()
        self.customer = User.objects.create_user(
            email="c@example.com", password="Password123!", full_name="Cust", role=User.Role.CUSTOMER
        )
        self.other_customer = User.objects.create_user(
            email="other@example.com", password="Password123!", full_name="Other", role=User.Role.CUSTOMER
        )
        self.seller_user = User.objects.create_user(
            email="s@example.com", password="Password123!", full_name="Seller", role=User.Role.SELLER
        )
        self.seller = SellerProfile.objects.create(
            user=self.seller_user, store_name="AuditStore", slug="auditstore", kyc_status=SellerProfile.KycStatus.APPROVED
        )
        self.admin = User.objects.create_user(
            email="a@example.com", password="Password123!", full_name="Admin", role=User.Role.ADMIN
        )
        role = AdminRole.objects.create(name="Refunds", permissions=["refunds.manage"])
        UserAdminRole.objects.create(user=self.admin, role=role)

        cat = Category.objects.create(name="Gadgets", slug="gadgets")
        self.prod = Product.objects.create(
            seller=self.seller, category=cat, title="Smart Watch", slug="smart-watch", description="Watch", approval_status="APPROVED"
        )
        self.var = ProductVariant.objects.create(product=self.prod, sku="SW-1", mrp=Decimal("5000"), selling_price=Decimal("4000"))
        ProductImage.objects.create(product=self.prod, image_url="https://example.com/sw.jpg", is_primary=True)
        self.inv = Inventory.objects.create(variant=self.var, stock_on_hand=9, stock_reserved=0)

    def test_customer_cancel_suborder_restores_inventory_and_blocks_other_users(self):
        order = Order.objects.create(
            order_number="ORD-C1",
            user=self.customer,
            shipping_address_snapshot={"city": "BLR"},
            subtotal=Decimal("4000"),
            grand_total=Decimal("4000"),
            payment_method=Order.PaymentMethod.COD,
            idempotency_key="idem-c1",
        )
        sub = SubOrder.objects.create(
            sub_order_number="ORD-C1-S1", order=order, seller=self.seller, status=SubOrder.Status.PLACED, subtotal=Decimal("4000")
        )
        OrderItem.objects.create(
            sub_order=sub, variant=self.var, product_snapshot={"title": "Smart Watch"}, quantity=1, unit_price=Decimal("4000"), line_total=Decimal("4000")
        )

        # Other customer cannot cancel
        self.client.force_authenticate(user=self.other_customer)
        assert self.client.post(f"/api/v1/sub-orders/{sub.id}/cancel/").status_code == status.HTTP_404_NOT_FOUND

        # Owner cancels -> stock restored from 9 to 10
        self.client.force_authenticate(user=self.customer)
        res = self.client.post(f"/api/v1/sub-orders/{sub.id}/cancel/")
        assert res.status_code == status.HTTP_200_OK
        assert res.data["status"] == SubOrder.Status.CANCELLED
        self.inv.refresh_from_db()
        assert self.inv.stock_on_hand == 10

    def test_customer_return_request_seller_approval_and_admin_refund(self):
        order = Order.objects.create(
            order_number="ORD-R1",
            user=self.customer,
            shipping_address_snapshot={"city": "BLR"},
            subtotal=Decimal("4000"),
            grand_total=Decimal("4000"),
            payment_method=Order.PaymentMethod.RAZORPAY,
            payment_status=Order.PaymentStatus.PAID,
            idempotency_key="idem-r1",
        )
        payment = Payment.objects.create(order=order, amount=Decimal("4000"), status=Payment.Status.CAPTURED)
        sub = SubOrder.objects.create(
            sub_order_number="ORD-R1-S1", order=order, seller=self.seller, status=SubOrder.Status.DELIVERED, subtotal=Decimal("4000")
        )

        self.client.force_authenticate(user=self.customer)
        ret = self.client.post(f"/api/v1/sub-orders/{sub.id}/returns/", {"reason": "Wrong color"}, format="json")
        assert ret.status_code == status.HTTP_201_CREATED
        ret_id = ret.data["id"]

        self.client.force_authenticate(user=self.seller_user)
        rev = self.client.post(f"/api/v1/seller/returns/{ret_id}/review/", {"status": "APPROVED"}, format="json")
        assert rev.status_code == status.HTTP_200_OK

        self.client.force_authenticate(user=self.admin)
        ref = self.client.post(
            "/api/v1/admin/refunds/",
            {"payment": str(payment.id), "sub_order": str(sub.id), "amount": "4000.00", "reason": "Approved return"},
            format="json",
        )
        assert ref.status_code == status.HTTP_201_CREATED

    def test_product_listing_query_count_bounded(self, django_assert_num_queries):
        # Create 5 products to ensure no N+1 queries on images or variants
        cat = Category.objects.first()
        for i in range(5):
            p = Product.objects.create(
                seller=self.seller, category=cat, title=f"Item {i}", slug=f"item-{i}", description="D", approval_status="APPROVED"
            )
            v = ProductVariant.objects.create(product=p, sku=f"SKU-{i}", mrp=Decimal("100"), selling_price=Decimal("80"))
            ProductImage.objects.create(product=p, image_url=f"https://example.com/{i}.jpg", is_primary=True)
            Inventory.objects.create(variant=v, stock_on_hand=5, stock_reserved=0)

        with django_assert_num_queries(5):
            res = self.client.get("/api/v1/products/")
            assert res.status_code == status.HTTP_200_OK
