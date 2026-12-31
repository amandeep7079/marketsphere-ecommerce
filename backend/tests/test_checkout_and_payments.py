from decimal import Decimal
import hashlib
import hmac
import json
import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.cart.models import Cart, CartItem
from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory, StockReservation
from apps.orders.models import Order, SubOrder
from apps.payments.models import Payment
from apps.payments.razorpay_client import get_razorpay_key_secret, get_razorpay_webhook_secret
from apps.promotions.models import Coupon
from apps.sellers.models import SellerProfile
from apps.users.models import Address, User


def _sign_checkout(rzp_order_id: str, rzp_payment_id: str) -> str:
    secret = get_razorpay_key_secret().encode("utf-8")
    msg = f"{rzp_order_id}|{rzp_payment_id}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def _sign_webhook(raw_body: bytes) -> str:
    secret = get_razorpay_webhook_secret().encode("utf-8")
    return hmac.new(secret, raw_body, hashlib.sha256).hexdigest()


@pytest.mark.django_db
class TestCheckoutAndPayments:
    def setup_method(self):
        self.client = APIClient()
        self.customer = User.objects.create_user(
            email="buyer@example.com", password="Password123!", full_name="Buyer", role=User.Role.CUSTOMER
        )
        self.address = Address.objects.create(
            user=self.customer,
            label="Home",
            recipient_name="Buyer",
            phone="9999999999",
            line1="10 MG Road",
            city="Bengaluru",
            state="KA",
            postal_code="560001",
            is_default=True,
        )

        s1_user = User.objects.create_user(email="s1@example.com", password="Password123!", full_name="S1", role=User.Role.SELLER)
        s2_user = User.objects.create_user(email="s2@example.com", password="Password123!", full_name="S2", role=User.Role.SELLER)
        self.seller1 = SellerProfile.objects.create(
            user=s1_user, store_name="TechHub", slug="techhub", kyc_status=SellerProfile.KycStatus.APPROVED
        )
        self.seller2 = SellerProfile.objects.create(
            user=s2_user, store_name="StyleHub", slug="stylehub", kyc_status=SellerProfile.KycStatus.APPROVED
        )

        cat = Category.objects.create(name="Electronics", slug="electronics")
        p1 = Product.objects.create(
            seller=self.seller1,
            category=cat,
            title="SSD 1TB",
            slug="ssd-1tb",
            description="Fast SSD",
            tax_rate=Decimal("18.00"),
            approval_status=Product.ApprovalStatus.APPROVED,
        )
        self.v1 = ProductVariant.objects.create(
            product=p1, sku="SSD-1", mrp=Decimal("6000.00"), selling_price=Decimal("5000.00")
        )
        self.inv1 = Inventory.objects.create(variant=self.v1, stock_on_hand=5, stock_reserved=0)

        p2 = Product.objects.create(
            seller=self.seller2,
            category=cat,
            title="USB Cable",
            slug="usb-cable",
            description="Cable",
            tax_rate=Decimal("18.00"),
            approval_status=Product.ApprovalStatus.APPROVED,
        )
        self.v2 = ProductVariant.objects.create(
            product=p2, sku="USB-1", mrp=Decimal("400.00"), selling_price=Decimal("300.00")
        )
        self.inv2 = Inventory.objects.create(variant=self.v2, stock_on_hand=5, stock_reserved=0)

        self.coupon = Coupon.objects.create(
            code="FLAT100",
            discount_type=Coupon.DiscountType.FLAT,
            discount_value=Decimal("100.00"),
            valid_from=timezone.now() - timezone.timedelta(days=1),
            valid_to=timezone.now() + timezone.timedelta(days=7),
        )

        self.cart = Cart.objects.create(user=self.customer, coupon=self.coupon)
        CartItem.objects.create(cart=self.cart, variant=self.v1, quantity=1)
        CartItem.objects.create(cart=self.cart, variant=self.v2, quantity=1)

    def test_successful_cod_checkout_splits_suborders_and_deducts_stock(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.post(
            "/api/v1/checkout/",
            {"address_id": str(self.address.id), "payment_method": "COD"},
            HTTP_IDEMPOTENCY_KEY="idem-cod-1",
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        assert len(res.data["order"]["sub_orders"]) == 2
        assert all(s["status"] == SubOrder.Status.PLACED for s in res.data["order"]["sub_orders"])

        self.inv1.refresh_from_db()
        self.inv2.refresh_from_db()
        assert self.inv1.stock_on_hand == 4
        assert self.inv2.stock_on_hand == 4
        assert self.cart.items.count() == 0

    def test_idempotent_checkout_prevents_duplicate_orders(self):
        self.client.force_authenticate(user=self.customer)
        r1 = self.client.post(
            "/api/v1/checkout/",
            {"address_id": str(self.address.id), "payment_method": "RAZORPAY"},
            HTTP_IDEMPOTENCY_KEY="idem-rzp-1",
            format="json",
        )
        r2 = self.client.post(
            "/api/v1/checkout/",
            {"address_id": str(self.address.id), "payment_method": "RAZORPAY"},
            HTTP_IDEMPOTENCY_KEY="idem-rzp-1",
            format="json",
        )
        assert r1.status_code == status.HTTP_201_CREATED
        assert r2.status_code == status.HTTP_200_OK
        assert r2.data["idempotent_replay"] is True
        assert Order.objects.count() == 1
        self.inv1.refresh_from_db()
        assert self.inv1.stock_reserved == 1

    def test_razorpay_verification_forged_signature_and_success(self):
        self.client.force_authenticate(user=self.customer)
        checkout = self.client.post(
            "/api/v1/checkout/",
            {"address_id": str(self.address.id), "payment_method": "RAZORPAY"},
            HTTP_IDEMPOTENCY_KEY="idem-rzp-2",
            format="json",
        )
        rzp_order_id = checkout.data["payment"]["razorpay_order_id"]

        # Forged signature must be rejected
        forged = self.client.post(
            "/api/v1/payments/razorpay/verify/",
            {
                "razorpay_order_id": rzp_order_id,
                "razorpay_payment_id": "pay_fake_123",
                "razorpay_signature": "bad_signature",
            },
            format="json",
        )
        assert forged.status_code == status.HTTP_400_BAD_REQUEST
        self.inv1.refresh_from_db()
        assert self.inv1.stock_on_hand == 5
        assert self.inv1.stock_reserved == 1

        # Valid signature commits stock and activates suborders
        sig = _sign_checkout(rzp_order_id, "pay_valid_123")
        valid = self.client.post(
            "/api/v1/payments/razorpay/verify/",
            {
                "razorpay_order_id": rzp_order_id,
                "razorpay_payment_id": "pay_valid_123",
                "razorpay_signature": sig,
            },
            format="json",
        )
        assert valid.status_code == status.HTTP_200_OK
        assert valid.data["order"]["payment_status"] == Order.PaymentStatus.PAID
        self.inv1.refresh_from_db()
        assert self.inv1.stock_on_hand == 4
        assert self.inv1.stock_reserved == 0

    def test_payment_failure_releases_reserved_stock(self):
        self.client.force_authenticate(user=self.customer)
        checkout = self.client.post(
            "/api/v1/checkout/",
            {"address_id": str(self.address.id), "payment_method": "RAZORPAY"},
            HTTP_IDEMPOTENCY_KEY="idem-fail-1",
            format="json",
        )
        rzp_order_id = checkout.data["payment"]["razorpay_order_id"]

        fail_res = self.client.post(
            "/api/v1/payments/razorpay/failed/",
            {"razorpay_order_id": rzp_order_id, "reason": "Insufficient funds"},
            format="json",
        )
        assert fail_res.status_code == status.HTTP_200_OK
        assert fail_res.data["order"]["payment_status"] == Order.PaymentStatus.FAILED

        self.inv1.refresh_from_db()
        assert self.inv1.stock_on_hand == 5
        assert self.inv1.stock_reserved == 0
        assert StockReservation.objects.filter(status=StockReservation.Status.RELEASED).count() == 2

    def test_interrupted_payment_completed_by_idempotent_webhook(self):
        self.client.force_authenticate(user=self.customer)
        checkout = self.client.post(
            "/api/v1/checkout/",
            {"address_id": str(self.address.id), "payment_method": "RAZORPAY"},
            HTTP_IDEMPOTENCY_KEY="idem-webhook-1",
            format="json",
        )
        rzp_order_id = checkout.data["payment"]["razorpay_order_id"]

        # Customer closes tab before frontend verify; Razorpay sends webhook
        self.client.force_authenticate(user=None)
        payload = {
            "event": "payment.captured",
            "event_id": "evt_unique_999",
            "payload": {"payment": {"entity": {"id": "pay_wh_999", "order_id": rzp_order_id}}},
        }
        raw_body = json.dumps(payload).encode("utf-8")

        # Invalid webhook signature rejected
        bad_wh = self.client.post(
            "/api/v1/payments/razorpay/webhook/",
            data=raw_body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE="invalid_sig",
        )
        assert bad_wh.status_code == status.HTTP_400_BAD_REQUEST

        # Valid webhook processed
        good_sig = _sign_webhook(raw_body)
        wh1 = self.client.post(
            "/api/v1/payments/razorpay/webhook/",
            data=raw_body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=good_sig,
        )
        assert wh1.status_code == status.HTTP_200_OK
        assert wh1.data["status"] == "processed"

        # Duplicate webhook event_id ignored idempotently
        wh2 = self.client.post(
            "/api/v1/payments/razorpay/webhook/",
            data=raw_body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=good_sig,
        )
        assert wh2.status_code == status.HTTP_200_OK
        assert wh2.data["status"] == "duplicate_ignored"

        self.inv1.refresh_from_db()
        assert self.inv1.stock_on_hand == 4
        assert self.inv1.stock_reserved == 0
        assert Payment.objects.get(razorpay_order_id=rzp_order_id).status == Payment.Status.CAPTURED
