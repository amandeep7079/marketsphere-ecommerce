from decimal import Decimal
import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.orders.models import Order, OrderItem, SubOrder
from apps.payments.models import Payment
from apps.sellers.models import CommissionRule, SellerProfile, TransactionLedger
from apps.users.models import AdminRole, User, UserAdminRole


@pytest.mark.django_db
class TestSellerAndAdminDashboardsAndRBAC:
    def setup_method(self):
        self.client = APIClient()

        self.customer = User.objects.create_user(
            email="cust@example.com", password="Password123!", full_name="Cust", role=User.Role.CUSTOMER
        )
        self.seller1_user = User.objects.create_user(
            email="s1@example.com", password="Password123!", full_name="S1", role=User.Role.SELLER
        )
        self.seller2_user = User.objects.create_user(
            email="s2@example.com", password="Password123!", full_name="S2", role=User.Role.SELLER
        )

        self.unprivileged_admin = User.objects.create_user(
            email="ops@example.com", password="Password123!", full_name="Ops", role=User.Role.ADMIN
        )
        self.super_admin = User.objects.create_user(
            email="super@example.com", password="Password123!", full_name="Super", role=User.Role.ADMIN
        )
        full_role = AdminRole.objects.create(
            name="SuperOps",
            permissions=[
                "analytics.view",
                "users.manage",
                "sellers.verify",
                "orders.manage",
                "refunds.manage",
                "commissions.manage",
            ],
        )
        UserAdminRole.objects.create(user=self.super_admin, role=full_role)

    def test_strict_rbac_access_restrictions(self):
        # Customer blocked from all seller & admin endpoints
        self.client.force_authenticate(user=self.customer)
        assert self.client.get("/api/v1/seller/dashboard/").status_code == status.HTTP_403_FORBIDDEN
        assert self.client.get("/api/v1/admin/dashboard/").status_code == status.HTTP_403_FORBIDDEN

        # Admin without permission blocked
        self.client.force_authenticate(user=self.unprivileged_admin)
        assert self.client.get("/api/v1/admin/dashboard/").status_code == status.HTTP_403_FORBIDDEN
        assert self.client.get("/api/v1/admin/sellers/").status_code == status.HTTP_403_FORBIDDEN

        # Seller before KYC approval can submit onboarding, but is blocked from seller dashboard
        self.client.force_authenticate(user=self.seller1_user)
        assert self.client.get("/api/v1/seller/dashboard/").status_code == status.HTTP_403_FORBIDDEN
        onboard = self.client.post(
            "/api/v1/seller/onboarding/",
            {"store_name": "Alpha Store", "gstin": "29ABCDE1234F1Z5"},
            format="json",
        )
        assert onboard.status_code == status.HTTP_201_CREATED
        assert self.client.get("/api/v1/seller/dashboard/").status_code == status.HTTP_403_FORBIDDEN

    def test_seller_fulfillment_commission_ledger_and_admin_refund(self):
        seller1 = SellerProfile.objects.create(
            user=self.seller1_user, store_name="Alpha", slug="alpha", kyc_status=SellerProfile.KycStatus.PENDING
        )
        seller2 = SellerProfile.objects.create(
            user=self.seller2_user, store_name="Beta", slug="beta", kyc_status=SellerProfile.KycStatus.APPROVED
        )

        # Admin approves Seller 1 and sets 12% commission on Electronics
        self.client.force_authenticate(user=self.super_admin)
        assert (
            self.client.patch(
                f"/api/v1/admin/sellers/{seller1.id}/verify/",
                {"kyc_status": SellerProfile.KycStatus.APPROVED},
                format="json",
            ).status_code
            == status.HTTP_200_OK
        )
        cat = Category.objects.create(name="Electronics", slug="electronics")
        assert (
            self.client.post(
                "/api/v1/admin/commissions/",
                {"category": str(cat.id), "rate_percent": "12.00", "effective_from": timezone.now().isoformat()},
                format="json",
            ).status_code
            == status.HTTP_201_CREATED
        )

        prod = Product.objects.create(
            seller=seller1, category=cat, title="Speaker", slug="speaker", description="BT", approval_status="APPROVED"
        )
        var = ProductVariant.objects.create(product=prod, sku="SPK-1", mrp=Decimal("2000"), selling_price=Decimal("1000"))
        Inventory.objects.create(variant=var, stock_on_hand=10, stock_reserved=0)

        order = Order.objects.create(
            order_number="ORD-900",
            user=self.customer,
            shipping_address_snapshot={"city": "BLR"},
            subtotal=Decimal("1000.00"),
            grand_total=Decimal("1000.00"),
            payment_method=Order.PaymentMethod.RAZORPAY,
            payment_status=Order.PaymentStatus.PAID,
            idempotency_key="idem-900",
        )
        payment = Payment.objects.create(order=order, amount=Decimal("1000.00"), status=Payment.Status.CAPTURED)
        sub = SubOrder.objects.create(
            sub_order_number="ORD-900-S1",
            order=order,
            seller=seller1,
            status=SubOrder.Status.PLACED,
            subtotal=Decimal("1000.00"),
        )
        OrderItem.objects.create(
            sub_order=sub, variant=var, product_snapshot={"title": "Speaker"}, quantity=1, unit_price=Decimal("1000"), line_total=Decimal("1000")
        )

        # Cross-seller isolation: Seller 2 cannot transition Seller 1's suborder
        self.client.force_authenticate(user=self.seller2_user)
        assert (
            self.client.post(f"/api/v1/seller/sub-orders/{sub.id}/transition/", {"status": "CONFIRMED"}, format="json").status_code
            == status.HTTP_404_NOT_FOUND
        )

        # Seller 1 fulfills suborder through DELIVERED -> computes 12% commission + ledger
        self.seller1_user.refresh_from_db()
        self.client.force_authenticate(user=self.seller1_user)
        for st, extra in [
            ("CONFIRMED", {}),
            ("PACKED", {}),
            ("SHIPPED", {"carrier_name": "BlueDart", "tracking_number": "BD123"}),
            ("DELIVERED", {}),
        ]:
            res = self.client.post(f"/api/v1/seller/sub-orders/{sub.id}/transition/", {"status": st, **extra}, format="json")
            assert res.status_code == status.HTTP_200_OK

        sub.refresh_from_db()
        assert sub.commission_rate == Decimal("12.00")
        assert sub.commission_amount == Decimal("120.00")
        assert sub.seller_net_amount == Decimal("880.00")

        settlement_res = self.client.get("/api/v1/seller/settlements/")
        assert Decimal(settlement_res.data["current_balance"]) == Decimal("880.00")

        # Admin issues refund -> records REFUND_DEBIT in ledger
        self.client.force_authenticate(user=self.super_admin)
        refund_res = self.client.post(
            "/api/v1/admin/refunds/",
            {"payment": str(payment.id), "sub_order": str(sub.id), "amount": "1000.00", "reason": "Damaged"},
            format="json",
        )
        assert refund_res.status_code == status.HTTP_201_CREATED
        assert TransactionLedger.objects.filter(seller=seller1, entry_type=TransactionLedger.EntryType.REFUND_DEBIT).exists()

        # Admin analytics reflects GMV and commission
        dash = self.client.get("/api/v1/admin/dashboard/")
        assert dash.status_code == status.HTTP_200_OK
        assert Decimal(dash.data["commission_revenue"]) == Decimal("120.00")
