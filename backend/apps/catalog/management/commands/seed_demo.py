from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.inventory.models import Inventory
from apps.promotions.models import Coupon
from apps.sellers.models import CommissionRule, SellerProfile
from apps.users.models import Address, AdminRole, CustomerProfile, User, UserAdminRole


class Command(BaseCommand):
    help = "Seed demo users, categories, products, inventory, and coupons for local testing."

    def handle(self, *args, **options):
        # 1. Users
        customer, _ = User.objects.get_or_create(
            email="customer@marketsphere.local",
            defaults={"full_name": "Aarav Sharma", "role": User.Role.CUSTOMER, "is_verified": True},
        )
        customer.set_password("DemoPass123!")
        customer.save()
        CustomerProfile.objects.get_or_create(user=customer, defaults={"loyalty_points": 250})
        Address.objects.get_or_create(
            user=customer,
            label="Home",
            defaults={
                "recipient_name": "Aarav Sharma",
                "phone": "9876543210",
                "line1": "42 Indiranagar 100ft Road",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560038",
                "is_default": True,
            },
        )

        s1_user, _ = User.objects.get_or_create(
            email="seller1@marketsphere.local",
            defaults={"full_name": "Vikram Tech", "role": User.Role.SELLER, "is_verified": True},
        )
        s1_user.set_password("DemoPass123!")
        s1_user.save()
        seller1, _ = SellerProfile.objects.get_or_create(
            user=s1_user,
            defaults={
                "store_name": "Apex Electronics",
                "slug": "apex-electronics",
                "gstin": "29ABCDE1234F1Z5",
                "kyc_status": SellerProfile.KycStatus.APPROVED,
                "rating_avg": Decimal("4.60"),
            },
        )

        s2_user, _ = User.objects.get_or_create(
            email="seller2@marketsphere.local",
            defaults={"full_name": "Meera Style", "role": User.Role.SELLER, "is_verified": True},
        )
        s2_user.set_password("DemoPass123!")
        s2_user.save()
        seller2, _ = SellerProfile.objects.get_or_create(
            user=s2_user,
            defaults={
                "store_name": "Urban Threads",
                "slug": "urban-threads",
                "gstin": "27XYZAB5678G1Z2",
                "kyc_status": SellerProfile.KycStatus.APPROVED,
                "rating_avg": Decimal("4.40"),
            },
        )

        admin_user, _ = User.objects.get_or_create(
            email="admin@marketsphere.local",
            defaults={"full_name": "Platform SuperAdmin", "role": User.Role.ADMIN, "is_verified": True, "is_staff": True, "is_superuser": True},
        )
        admin_user.set_password("DemoPass123!")
        admin_user.save()
        role, _ = AdminRole.objects.get_or_create(
            name="SuperAdmin",
            defaults={
                "permissions": [
                    "analytics.view",
                    "users.manage",
                    "sellers.verify",
                    "catalog.manage",
                    "catalog.moderate",
                    "orders.manage",
                    "refunds.manage",
                    "commissions.manage",
                    "cms.manage",
                    "audit.view",
                ]
            },
        )
        UserAdminRole.objects.get_or_create(user=admin_user, role=role)

        # 2. Categories & Subcategories
        electronics, _ = Category.objects.get_or_create(slug="electronics", defaults={"name": "Electronics", "sort_order": 1})
        smartphones, _ = Category.objects.get_or_create(slug="smartphones", defaults={"name": "Smartphones", "parent": electronics, "sort_order": 1})
        laptops, _ = Category.objects.get_or_create(slug="laptops", defaults={"name": "Laptops", "parent": electronics, "sort_order": 2})

        fashion, _ = Category.objects.get_or_create(slug="fashion", defaults={"name": "Fashion", "sort_order": 2})
        footwear, _ = Category.objects.get_or_create(slug="footwear", defaults={"name": "Footwear", "parent": fashion, "sort_order": 1})

        home, _ = Category.objects.get_or_create(slug="home-kitchen", defaults={"name": "Home & Kitchen", "sort_order": 3})

        CommissionRule.objects.get_or_create(
            category=electronics,
            seller=None,
            defaults={"rate_percent": Decimal("8.00"), "effective_from": timezone.now() - timezone.timedelta(days=1)},
        )

        # 3. Demo Products
        demo_products = [
            {
                "seller": seller1,
                "category": smartphones,
                "title": "Nova Pro 5G Smartphone (128GB)",
                "slug": "nova-pro-5g-128gb",
                "brand": "Nova",
                "description": "6.7-inch AMOLED 120Hz display, 50MP OIS camera, 5000mAh fast-charging battery.",
                "avg_rating": Decimal("4.60"),
                "review_count": 142,
                "sku": "NOVA-PRO-128-BLK",
                "attrs": {"color": "Obsidian Black", "storage": "128GB"},
                "mrp": Decimal("24999.00"),
                "price": Decimal("19999.00"),
                "stock": 25,
                "img": "https://picsum.photos/seed/novaphone/600/600",
            },
            {
                "seller": seller1,
                "category": laptops,
                "title": "ZenBook Air 14 Ultrabook",
                "slug": "zenbook-air-14-ultrabook",
                "brand": "ZenTech",
                "description": "Ultra-lightweight aluminum chassis, 16GB RAM, 512GB NVMe SSD, 14-hour battery life.",
                "avg_rating": Decimal("4.80"),
                "review_count": 89,
                "sku": "ZEN-AIR-14-SLV",
                "attrs": {"ram": "16GB", "storage": "512GB"},
                "mrp": Decimal("74990.00"),
                "price": Decimal("62990.00"),
                "stock": 12,
                "img": "https://picsum.photos/seed/zenlaptop/600/600",
            },
            {
                "seller": seller1,
                "category": electronics,
                "title": "Pulse ANC Wireless Headphones",
                "slug": "pulse-anc-wireless-headphones",
                "brand": "PulseAudio",
                "description": "Active Noise Cancellation, 40-hour playback, multipoint Bluetooth 5.3.",
                "avg_rating": Decimal("4.40"),
                "review_count": 210,
                "sku": "PULSE-ANC-BLU",
                "attrs": {"color": "Midnight Blue"},
                "mrp": Decimal("5999.00"),
                "price": Decimal("3499.00"),
                "stock": 40,
                "img": "https://picsum.photos/seed/pulseanc/600/600",
            },
            {
                "seller": seller2,
                "category": footwear,
                "title": "StrideMax Running Sneakers",
                "slug": "stridemax-running-sneakers",
                "brand": "StrideMax",
                "description": "Breathable knit upper with responsive EVA cushioning for daily road runs.",
                "avg_rating": Decimal("4.50"),
                "review_count": 76,
                "sku": "STRIDE-RUN-9",
                "attrs": {"size": "UK 9", "color": "White/Navy"},
                "mrp": Decimal("3999.00"),
                "price": Decimal("2199.00"),
                "stock": 30,
                "img": "https://picsum.photos/seed/stridemax/600/600",
            },
            {
                "seller": seller2,
                "category": fashion,
                "title": "Classic Oxford Cotton Shirt",
                "slug": "classic-oxford-cotton-shirt",
                "brand": "Urban Threads",
                "description": "100% combed cotton breathable Oxford weave tailored for casual and workwear.",
                "avg_rating": Decimal("4.30"),
                "review_count": 54,
                "sku": "UT-OXF-L-BLU",
                "attrs": {"size": "L", "color": "Sky Blue"},
                "mrp": Decimal("1999.00"),
                "price": Decimal("1199.00"),
                "stock": 50,
                "img": "https://picsum.photos/seed/oxfordshirt/600/600",
            },
            {
                "seller": seller2,
                "category": home,
                "title": "AeroBrew Espresso & Drip Maker",
                "slug": "aerobrew-espresso-drip-maker",
                "brand": "HomeCraft",
                "description": "15-bar pressure pump with stainless steel frothing wand for café-style coffee.",
                "avg_rating": Decimal("4.70"),
                "review_count": 38,
                "sku": "HC-BREW-01",
                "attrs": {"capacity": "1.2L"},
                "mrp": Decimal("9999.00"),
                "price": Decimal("7499.00"),
                "stock": 15,
                "img": "https://picsum.photos/seed/aerobrew/600/600",
            },
            {
                "seller": seller1,
                "category": smartphones,
                "title": "PixelWave S24 5G (256GB)",
                "slug": "pixelwave-s24-5g-256gb",
                "brand": "PixelWave",
                "description": "Flagship triple-camera 5G smartphone with 256GB UFS 4.0 storage and wireless charging.",
                "avg_rating": Decimal("4.75"),
                "review_count": 194,
                "sku": "PW-S24-256",
                "attrs": {"color": "Titanium Gray", "storage": "256GB"},
                "mrp": Decimal("54999.00"),
                "price": Decimal("46999.00"),
                "stock": 18,
                "img": "https://picsum.photos/seed/pixelwave/600/600",
            },
            {
                "seller": seller1,
                "category": laptops,
                "title": "CreatorBook Pro 16 (RTX Edition)",
                "slug": "creatorbook-pro-16-rtx",
                "brand": "ZenTech",
                "description": "16-inch QHD+ 165Hz display, 32GB RAM, 1TB SSD, built for creators and developers.",
                "avg_rating": Decimal("4.90"),
                "review_count": 63,
                "sku": "CB-PRO-16-1TB",
                "attrs": {"ram": "32GB", "storage": "1TB"},
                "mrp": Decimal("119990.00"),
                "price": Decimal("98990.00"),
                "stock": 8,
                "img": "https://picsum.photos/seed/creatorbook/600/600",
            },
            {
                "seller": seller1,
                "category": electronics,
                "title": "ChronoFit AMOLED Smartwatch",
                "slug": "chronofit-amoled-smartwatch",
                "brand": "ChronoFit",
                "description": "1.43-inch Always-On AMOLED, Bluetooth calling, SpO2 & 10-day battery life.",
                "avg_rating": Decimal("4.45"),
                "review_count": 312,
                "sku": "CF-WATCH-BLK",
                "attrs": {"color": "Matte Black", "strap": "Silicone"},
                "mrp": Decimal("4999.00"),
                "price": Decimal("2999.00"),
                "stock": 45,
                "img": "https://picsum.photos/seed/chronofit/600/600",
            },
            {
                "seller": seller1,
                "category": electronics,
                "title": "KeyForge Mechanical RGB Keyboard",
                "slug": "keyforge-mechanical-rgb-keyboard",
                "brand": "KeyForge",
                "description": "Hot-swappable tactile switches, PBT keycaps, USB-C & Bluetooth tri-mode connectivity.",
                "avg_rating": Decimal("4.65"),
                "review_count": 128,
                "sku": "KF-MECH-75",
                "attrs": {"switch": "Brown Tactile", "layout": "75%"},
                "mrp": Decimal("6499.00"),
                "price": Decimal("4799.00"),
                "stock": 22,
                "img": "https://picsum.photos/seed/keyforge/600/600",
            },
            {
                "seller": seller2,
                "category": fashion,
                "title": "DenimCraft Slim Stretch Jeans",
                "slug": "denimcraft-slim-stretch-jeans",
                "brand": "Urban Threads",
                "description": "Mid-rise slim-fit indigo denim with 2% elastane for all-day comfort.",
                "avg_rating": Decimal("4.35"),
                "review_count": 91,
                "sku": "UT-DNM-32-IND",
                "attrs": {"size": "32", "color": "Dark Indigo"},
                "mrp": Decimal("2499.00"),
                "price": Decimal("1499.00"),
                "stock": 35,
                "img": "https://picsum.photos/seed/denimjeans/600/600",
            },
            {
                "seller": seller2,
                "category": footwear,
                "title": "UrbanLoft Leather Loafers",
                "slug": "urbanloft-leather-loafers",
                "brand": "UrbanLoft",
                "description": "Hand-stitched genuine leather slip-ons with cushioned memory foam insole.",
                "avg_rating": Decimal("4.55"),
                "review_count": 47,
                "sku": "UL-LOAF-9-BRN",
                "attrs": {"size": "UK 9", "color": "Tan Brown"},
                "mrp": Decimal("4499.00"),
                "price": Decimal("2799.00"),
                "stock": 20,
                "img": "https://picsum.photos/seed/loafers/600/600",
            },
            {
                "seller": seller2,
                "category": home,
                "title": "CrispAir Digital Air Fryer (5.5L)",
                "slug": "crispair-digital-air-fryer-5l",
                "brand": "HomeCraft",
                "description": "1700W rapid air circulation with 8 preset cooking modes and non-stick basket.",
                "avg_rating": Decimal("4.70"),
                "review_count": 165,
                "sku": "HC-AIRF-55",
                "attrs": {"capacity": "5.5L", "color": "Black/Steel"},
                "mrp": Decimal("7999.00"),
                "price": Decimal("5299.00"),
                "stock": 18,
                "img": "https://picsum.photos/seed/airfryer/600/600",
            },
            {
                "seller": seller2,
                "category": home,
                "title": "LuxeWeave 400TC Cotton Bedsheet Set",
                "slug": "luxeweave-400tc-cotton-bedsheet",
                "brand": "LuxeWeave",
                "description": "King-size 100% sateen-weave cotton bedsheet with 2 matching pillow covers.",
                "avg_rating": Decimal("4.60"),
                "review_count": 82,
                "sku": "LW-KING-SAGE",
                "attrs": {"size": "King", "color": "Sage Green"},
                "mrp": Decimal("2999.00"),
                "price": Decimal("1799.00"),
                "stock": 28,
                "img": "https://picsum.photos/seed/bedsheet/600/600",
            },
        ]

        for item in demo_products:
            prod, created = Product.objects.get_or_create(
                slug=item["slug"],
                defaults={
                    "seller": item["seller"],
                    "category": item["category"],
                    "title": item["title"],
                    "brand": item["brand"],
                    "description": item["description"],
                    "approval_status": Product.ApprovalStatus.APPROVED,
                    "is_active": True,
                    "avg_rating": item["avg_rating"],
                    "review_count": item["review_count"],
                },
            )
            if created:
                var = ProductVariant.objects.create(
                    product=prod,
                    sku=item["sku"],
                    attributes=item["attrs"],
                    mrp=item["mrp"],
                    selling_price=item["price"],
                )
                Inventory.objects.create(variant=var, stock_on_hand=item["stock"], stock_reserved=0)
                ProductImage.objects.create(product=prod, variant=var, image_url=item["img"], is_primary=True)

        # 4. Demo Coupon
        Coupon.objects.get_or_create(
            code="WELCOME10",
            defaults={
                "description": "10% off up to ₹500",
                "discount_type": Coupon.DiscountType.PERCENT,
                "discount_value": Decimal("10.00"),
                "max_discount": Decimal("500.00"),
                "min_order_amount": Decimal("500.00"),
                "valid_from": timezone.now() - timezone.timedelta(days=1),
                "valid_to": timezone.now() + timezone.timedelta(days=90),
            },
        )

        self.stdout.write(self.style.SUCCESS("Seeded demo accounts, categories, 6 products, and WELCOME10 coupon."))
