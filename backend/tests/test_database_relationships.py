from decimal import Decimal
import pytest
from django.db import IntegrityError
from django.utils import timezone

from apps.cart.models import Cart, CartItem, WishlistItem
from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.inventory.models import Inventory, StockReservation
from apps.orders.models import Order, OrderItem, ReturnRequest, Shipment, SubOrder
from apps.payments.models import Payment, PaymentWebhookEvent, Refund
from apps.promotions.models import Coupon, CouponUsage
from apps.reviews.models import Review
from apps.sellers.models import CommissionRule, SellerProfile, SellerSettlement, TransactionLedger
from apps.users.models import Address, CustomerProfile, User


@pytest.mark.django_db
class TestDatabaseRelationshipsAndConstraints:
    def test_full_multi_vendor_order_graph(self):
        customer = User.objects.create_user(
            email="buyer@example.com", password="Password123!", full_name="Buyer", role=User.Role.CUSTOMER
        )
        CustomerProfile.objects.create(user=customer, loyalty_points=100)
        Address.objects.create(
            user=customer,
            label="Home",
            recipient_name="Buyer",
            phone="9999999999",
            line1="10 MG Road",
            city="Bengaluru",
            state="KA",
            postal_code="560001",
            is_default=True,
        )

        s_user1 = User.objects.create_user(email="s1@example.com", password="Password123!", full_name="S1", role=User.Role.SELLER)
        s_user2 = User.objects.create_user(email="s2@example.com", password="Password123!", full_name="S2", role=User.Role.SELLER)
        seller1 = SellerProfile.objects.create(user=s_user1, store_name="TechStore", slug="techstore")
        seller2 = SellerProfile.objects.create(user=s_user2, store_name="FashionHub", slug="fashionhub")

        root_cat = Category.objects.create(name="Electronics", slug="electronics")
        sub_cat = Category.objects.create(name="Mobiles", slug="mobiles", parent=root_cat)
        CommissionRule.objects.create(category=sub_cat, rate_percent=Decimal("8.50"), effective_from=timezone.now())

        p1 = Product.objects.create(
            seller=seller1, category=sub_cat, title="Phone X", slug="phone-x", description="Smartphone"
        )
        v1 = ProductVariant.objects.create(
            product=p1, sku="PHX-128", attributes={"storage": "128GB"}, mrp=Decimal("20000"), selling_price=Decimal("18000")
        )
        ProductImage.objects.create(product=p1, variant=v1, image_url="https://example.com/p1.jpg", is_primary=True)
        Inventory.objects.create(variant=v1, stock_on_hand=10, stock_reserved=0)

        p2 = Product.objects.create(
            seller=seller2, category=root_cat, title="Cotton Tee", slug="cotton-tee", description="T-Shirt"
        )
        v2 = ProductVariant.objects.create(
            product=p2, sku="TEE-L", attributes={"size": "L"}, mrp=Decimal("999"), selling_price=Decimal("499")
        )
        Inventory.objects.create(variant=v2, stock_on_hand=20, stock_reserved=0)

        coupon = Coupon.objects.create(
            code="SAVE100",
            discount_type=Coupon.DiscountType.FLAT,
            discount_value=Decimal("100.00"),
            valid_from=timezone.now(),
            valid_to=timezone.now() + timezone.timedelta(days=7),
        )
        cart = Cart.objects.create(user=customer, coupon=coupon)
        CartItem.objects.create(cart=cart, variant=v1, quantity=1)
        CartItem.objects.create(cart=cart, variant=v2, quantity=2)
        WishlistItem.objects.create(user=customer, product=p1)

        order = Order.objects.create(
            order_number="ORD-1001",
            user=customer,
            coupon=coupon,
            shipping_address_snapshot={"city": "Bengaluru"},
            subtotal=Decimal("18998.00"),
            discount_total=Decimal("100.00"),
            grand_total=Decimal("18898.00"),
            payment_method=Order.PaymentMethod.RAZORPAY,
            idempotency_key="idem-1001",
        )
        CouponUsage.objects.create(coupon=coupon, user=customer, order=order)
        StockReservation.objects.create(
            variant=v1, order=order, quantity=1, expires_at=timezone.now() + timezone.timedelta(minutes=15)
        )

        sub1 = SubOrder.objects.create(
            sub_order_number="ORD-1001-S1",
            order=order,
            seller=seller1,
            subtotal=Decimal("18000.00"),
            commission_rate=Decimal("8.50"),
            commission_amount=Decimal("1530.00"),
            seller_net_amount=Decimal("16470.00"),
        )
        sub2 = SubOrder.objects.create(
            sub_order_number="ORD-1001-S2",
            order=order,
            seller=seller2,
            subtotal=Decimal("998.00"),
        )
        oi1 = OrderItem.objects.create(
            sub_order=sub1,
            variant=v1,
            product_snapshot={"title": p1.title, "sku": v1.sku},
            quantity=1,
            unit_price=Decimal("18000.00"),
            line_total=Decimal("18000.00"),
        )
        Shipment.objects.create(sub_order=sub1, carrier_name="Delhivery", tracking_number="TRK123")

        payment = Payment.objects.create(
            order=order, razorpay_order_id="order_rzp_1", amount=Decimal("18898.00"), status=Payment.Status.CAPTURED
        )
        PaymentWebhookEvent.objects.create(event_id="evt_1", event_type="payment.captured", payload={"ok": True})

        ret = ReturnRequest.objects.create(sub_order=sub1, order_item=oi1, user=customer, reason="Defective")
        Refund.objects.create(payment=payment, sub_order=sub1, return_request=ret, amount=Decimal("18000.00"))

        settlement = SellerSettlement.objects.create(
            seller=seller1,
            period_start=timezone.now() - timezone.timedelta(days=7),
            period_end=timezone.now(),
            gross_amount=Decimal("18000.00"),
            commission_total=Decimal("1530.00"),
            net_payout=Decimal("16470.00"),
        )
        TransactionLedger.objects.create(
            seller=seller1,
            sub_order=sub1,
            settlement=settlement,
            entry_type=TransactionLedger.EntryType.SALE_CREDIT,
            amount=Decimal("18000.00"),
            balance_after=Decimal("18000.00"),
        )
        Review.objects.create(product=p1, user=customer, order_item=oi1, rating=5, is_verified_purchase=True)

        assert order.sub_orders.count() == 2
        assert sub1.items.count() == 1
        assert sub2.seller == seller2

    def test_inventory_overselling_constraint(self):
        s_user = User.objects.create_user(email="s@example.com", password="Password123!", full_name="S", role=User.Role.SELLER)
        seller = SellerProfile.objects.create(user=s_user, store_name="Store", slug="store")
        cat = Category.objects.create(name="Cat", slug="cat")
        prod = Product.objects.create(seller=seller, category=cat, title="Item", slug="item", description="Desc")
        var = ProductVariant.objects.create(product=prod, sku="SKU-1", mrp=Decimal("100"), selling_price=Decimal("90"))

        with pytest.raises(IntegrityError):
            Inventory.objects.create(variant=var, stock_on_hand=5, stock_reserved=6)

    def test_review_rating_constraint(self):
        user = User.objects.create_user(email="r@example.com", password="Password123!", full_name="R", role=User.Role.CUSTOMER)
        s_user = User.objects.create_user(email="sr@example.com", password="Password123!", full_name="SR", role=User.Role.SELLER)
        seller = SellerProfile.objects.create(user=s_user, store_name="StoreR", slug="storer")
        cat = Category.objects.create(name="CatR", slug="catr")
        prod = Product.objects.create(seller=seller, category=cat, title="ItemR", slug="itemr", description="Desc")

        with pytest.raises(IntegrityError):
            Review.objects.create(product=prod, user=user, rating=6)
