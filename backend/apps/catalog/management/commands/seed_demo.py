from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.inventory.models import Inventory
from apps.promotions.models import Coupon
from apps.sellers.models import CommissionRule, SellerProfile
from apps.users.models import Address, AdminRole, CustomerProfile, User, UserAdminRole


class Command(BaseCommand):
    help = "Seed demo users, categories, multi-variant products with galleries, inventory, and coupons."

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
            defaults={
                "full_name": "Platform SuperAdmin",
                "role": User.Role.ADMIN,
                "is_verified": True,
                "is_staff": True,
                "is_superuser": True,
            },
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

        # 3. Relevant Products with Multi-Image Galleries & Multiple Variants
        demo_products = [
            {
                "seller": seller1,
                "category": smartphones,
                "title": "Apple iPhone 15 Pro (Space Black / Titanium)",
                "slug": "nova-pro-5g-128gb",
                "brand": "Apple",
                "description": "Super Retina XDR display, A17 Pro chip, Pro camera system with 5x optical zoom and USB-C.",
                "avg_rating": Decimal("4.80"),
                "review_count": 342,
                "variants": [
                    {"sku": "IPH15P-128-BLK", "attrs": {"color": "Space Black", "storage": "128GB"}, "mrp": Decimal("134900.00"), "price": Decimal("119900.00"), "stock": 18},
                    {"sku": "IPH15P-256-SLV", "attrs": {"color": "Natural Titanium", "storage": "256GB"}, "mrp": Decimal("144900.00"), "price": Decimal("129900.00"), "stock": 12},
                    {"sku": "IPH15P-512-BLU", "attrs": {"color": "Blue Titanium", "storage": "512GB"}, "mrp": Decimal("164900.00"), "price": Decimal("149900.00"), "stock": 6},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/smartphones/iphone-6/1.webp",
                    "https://cdn.dummyjson.com/product-images/smartphones/iphone-6/2.webp",
                    "https://cdn.dummyjson.com/product-images/smartphones/iphone-6/3.webp",
                ],
            },
            {
                "seller": seller1,
                "category": smartphones,
                "title": "iPhone SE 5G Compact Edition",
                "slug": "pixelwave-s24-5g-256gb",
                "brand": "Apple",
                "description": "Pocket-friendly Retina HD display, A15 Bionic performance, Touch ID, and all-day battery.",
                "avg_rating": Decimal("4.60"),
                "review_count": 194,
                "variants": [
                    {"sku": "IPHSE-64-GLD", "attrs": {"color": "Gold", "storage": "64GB"}, "mrp": Decimal("49900.00"), "price": Decimal("42900.00"), "stock": 20},
                    {"sku": "IPHSE-128-SLV", "attrs": {"color": "Silver", "storage": "128GB"}, "mrp": Decimal("54900.00"), "price": Decimal("47900.00"), "stock": 15},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/smartphones/iphone-5s/1.webp",
                    "https://cdn.dummyjson.com/product-images/smartphones/iphone-5s/2.webp",
                    "https://cdn.dummyjson.com/product-images/smartphones/iphone-5s/3.webp",
                ],
            },
            {
                "seller": seller1,
                "category": laptops,
                "title": "MacBook Pro 14-inch (Space Grey)",
                "slug": "zenbook-air-14-ultrabook",
                "brand": "Apple",
                "description": "Liquid Retina XDR display, M3 Pro chip, 18-hour battery life, MagSafe 3 & Thunderbolt 4.",
                "avg_rating": Decimal("4.90"),
                "review_count": 215,
                "variants": [
                    {"sku": "MBP14-16-512", "attrs": {"ram": "16GB", "storage": "512GB SSD"}, "mrp": Decimal("169900.00"), "price": Decimal("154900.00"), "stock": 10},
                    {"sku": "MBP14-32-1TB", "attrs": {"ram": "32GB", "storage": "1TB SSD"}, "mrp": Decimal("209900.00"), "price": Decimal("189900.00"), "stock": 5},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/laptops/apple-macbook-pro-14-inch-space-grey/1.webp",
                    "https://cdn.dummyjson.com/product-images/laptops/apple-macbook-pro-14-inch-space-grey/2.webp",
                    "https://cdn.dummyjson.com/product-images/laptops/apple-macbook-pro-14-inch-space-grey/3.webp",
                ],
            },
            {
                "seller": seller1,
                "category": laptops,
                "title": "Asus Zenbook Pro Dual-Screen Laptop",
                "slug": "creatorbook-pro-16-rtx",
                "brand": "Asus",
                "description": "4K OLED touchscreen + ScreenPad Plus secondary display, RTX graphics, built for creators.",
                "avg_rating": Decimal("4.75"),
                "review_count": 88,
                "variants": [
                    {"sku": "ASUS-DUO-16-512", "attrs": {"ram": "16GB", "storage": "512GB"}, "mrp": Decimal("149990.00"), "price": Decimal("129990.00"), "stock": 8},
                    {"sku": "ASUS-DUO-32-1TB", "attrs": {"ram": "32GB", "storage": "1TB"}, "mrp": Decimal("179990.00"), "price": Decimal("159990.00"), "stock": 4},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/laptops/asus-zenbook-pro-dual-screen-laptop/1.webp",
                    "https://cdn.dummyjson.com/product-images/laptops/asus-zenbook-pro-dual-screen-laptop/2.webp",
                    "https://cdn.dummyjson.com/product-images/laptops/asus-zenbook-pro-dual-screen-laptop/3.webp",
                ],
            },
            {
                "seller": seller1,
                "category": electronics,
                "title": "Apple AirPods Pro (2nd Gen)",
                "slug": "pulse-anc-wireless-headphones",
                "brand": "Apple",
                "description": "Active Noise Cancellation, Transparency mode, Spatial Audio, and MagSafe Charging Case.",
                "avg_rating": Decimal("4.70"),
                "review_count": 410,
                "variants": [
                    {"sku": "AIRPODS-USBC", "attrs": {"edition": "USB-C MagSafe"}, "mrp": Decimal("24900.00"), "price": Decimal("21900.00"), "stock": 35},
                    {"sku": "AIRPODS-LIGHTNING", "attrs": {"edition": "Standard Case"}, "mrp": Decimal("21900.00"), "price": Decimal("18900.00"), "stock": 20},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mobile-accessories/apple-airpods/1.webp",
                    "https://cdn.dummyjson.com/product-images/mobile-accessories/apple-airpods/2.webp",
                    "https://cdn.dummyjson.com/product-images/mobile-accessories/apple-airpods/3.webp",
                ],
            },
            {
                "seller": seller1,
                "category": electronics,
                "title": "Amazon Echo Plus Smart Speaker",
                "slug": "echo-plus-smart-speaker",
                "brand": "Amazon",
                "description": "Dolby 360-degree audio with built-in Zigbee smart home hub and Alexa voice control.",
                "avg_rating": Decimal("4.50"),
                "review_count": 176,
                "variants": [
                    {"sku": "ECHO-PLUS-CHR", "attrs": {"color": "Charcoal"}, "mrp": Decimal("14999.00"), "price": Decimal("9999.00"), "stock": 25},
                    {"sku": "ECHO-PLUS-SND", "attrs": {"color": "Sandstone"}, "mrp": Decimal("14999.00"), "price": Decimal("9999.00"), "stock": 18},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mobile-accessories/amazon-echo-plus/1.webp",
                    "https://cdn.dummyjson.com/product-images/mobile-accessories/amazon-echo-plus/2.webp",
                ],
            },
            {
                "seller": seller1,
                "category": electronics,
                "title": "Longines Master Collection Chronograph",
                "slug": "chronofit-amoled-smartwatch",
                "brand": "Longines",
                "description": "Swiss automatic movement, sapphire crystal, stainless steel case with alligator leather strap.",
                "avg_rating": Decimal("4.85"),
                "review_count": 64,
                "variants": [
                    {"sku": "LONG-40MM-SLV", "attrs": {"dial": "40mm Silver", "strap": "Steel"}, "mrp": Decimal("185000.00"), "price": Decimal("165000.00"), "stock": 7},
                    {"sku": "LONG-42MM-BRN", "attrs": {"dial": "42mm White", "strap": "Brown Leather"}, "mrp": Decimal("195000.00"), "price": Decimal("174000.00"), "stock": 5},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mens-watches/longines-master-collection/1.webp",
                    "https://cdn.dummyjson.com/product-images/mens-watches/longines-master-collection/2.webp",
                    "https://cdn.dummyjson.com/product-images/mens-watches/longines-master-collection/3.webp",
                ],
            },
            {
                "seller": seller2,
                "category": fashion,
                "title": "Classic Brown Leather Belt Watch",
                "slug": "classic-brown-leather-watch",
                "brand": "ChronoCraft",
                "description": "Minimalist analog quartz watch with genuine brown leather strap and water resistance.",
                "avg_rating": Decimal("4.45"),
                "review_count": 112,
                "variants": [
                    {"sku": "CC-WATCH-TAN", "attrs": {"strap": "Tan Leather", "size": "40mm"}, "mrp": Decimal("4999.00"), "price": Decimal("2999.00"), "stock": 30},
                    {"sku": "CC-WATCH-ESP", "attrs": {"strap": "Espresso Leather", "size": "42mm"}, "mrp": Decimal("5299.00"), "price": Decimal("3299.00"), "stock": 22},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mens-watches/brown-leather-belt-watch/1.webp",
                    "https://cdn.dummyjson.com/product-images/mens-watches/brown-leather-belt-watch/2.webp",
                    "https://cdn.dummyjson.com/product-images/mens-watches/brown-leather-belt-watch/3.webp",
                ],
            },
            {
                "seller": seller2,
                "category": footwear,
                "title": "Nike Air Jordan 1 (Red & Black)",
                "slug": "stridemax-running-sneakers",
                "brand": "Nike",
                "description": "Iconic high-top leather silhouette with encapsulated Air-Sole cushioning and rubber cupsole.",
                "avg_rating": Decimal("4.85"),
                "review_count": 290,
                "variants": [
                    {"sku": "AJ1-RB-UK8", "attrs": {"size": "UK 8", "color": "Red / Black"}, "mrp": Decimal("16995.00"), "price": Decimal("14495.00"), "stock": 14},
                    {"sku": "AJ1-RB-UK9", "attrs": {"size": "UK 9", "color": "Red / Black"}, "mrp": Decimal("16995.00"), "price": Decimal("14495.00"), "stock": 16},
                    {"sku": "AJ1-RB-UK10", "attrs": {"size": "UK 10", "color": "Red / Black"}, "mrp": Decimal("16995.00"), "price": Decimal("14495.00"), "stock": 9},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-air-jordan-1-red-and-black/1.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-air-jordan-1-red-and-black/2.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-air-jordan-1-red-and-black/3.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-air-jordan-1-red-and-black/4.webp",
                ],
            },
            {
                "seller": seller2,
                "category": footwear,
                "title": "Nike Pro Sports Sneakers",
                "slug": "urbanloft-leather-loafers",
                "brand": "Nike",
                "description": "Lightweight synthetic upper with locked-in midfoot support and high-traction outsole.",
                "avg_rating": Decimal("4.55"),
                "review_count": 87,
                "variants": [
                    {"sku": "NIKE-PRO-UK8", "attrs": {"size": "UK 8", "color": "Black/White"}, "mrp": Decimal("7999.00"), "price": Decimal("5999.00"), "stock": 18},
                    {"sku": "NIKE-PRO-UK9", "attrs": {"size": "UK 9", "color": "Black/White"}, "mrp": Decimal("7999.00"), "price": Decimal("5999.00"), "stock": 20},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-baseball-cleats/1.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-baseball-cleats/2.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-baseball-cleats/3.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shoes/nike-baseball-cleats/4.webp",
                ],
            },
            {
                "seller": seller2,
                "category": fashion,
                "title": "Blue & Black Check Cotton Shirt",
                "slug": "classic-oxford-cotton-shirt",
                "brand": "Urban Threads",
                "description": "100% combed cotton tailored check shirt, breathable weave for everyday casual or office wear.",
                "avg_rating": Decimal("4.40"),
                "review_count": 154,
                "variants": [
                    {"sku": "UT-CHK-M", "attrs": {"size": "M", "color": "Blue/Black"}, "mrp": Decimal("1999.00"), "price": Decimal("1199.00"), "stock": 30},
                    {"sku": "UT-CHK-L", "attrs": {"size": "L", "color": "Blue/Black"}, "mrp": Decimal("1999.00"), "price": Decimal("1199.00"), "stock": 25},
                    {"sku": "UT-CHK-XL", "attrs": {"size": "XL", "color": "Blue/Black"}, "mrp": Decimal("1999.00"), "price": Decimal("1249.00"), "stock": 15},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mens-shirts/blue-&-black-check-shirt/1.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shirts/blue-&-black-check-shirt/2.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shirts/blue-&-black-check-shirt/3.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shirts/blue-&-black-check-shirt/4.webp",
                ],
            },
            {
                "seller": seller2,
                "category": fashion,
                "title": "Graphic Crew-Neck Cotton T-Shirt",
                "slug": "denimcraft-slim-stretch-jeans",
                "brand": "Aorus Apparel",
                "description": "Soft bio-washed 200 GSM cotton t-shirt with durable ribbed collar and modern relaxed fit.",
                "avg_rating": Decimal("4.35"),
                "review_count": 91,
                "variants": [
                    {"sku": "AA-TEE-M", "attrs": {"size": "M", "color": "Charcoal Black"}, "mrp": Decimal("1499.00"), "price": Decimal("899.00"), "stock": 40},
                    {"sku": "AA-TEE-L", "attrs": {"size": "L", "color": "Charcoal Black"}, "mrp": Decimal("1499.00"), "price": Decimal("899.00"), "stock": 35},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/mens-shirts/gigabyte-aorus-men-tshirt/1.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shirts/gigabyte-aorus-men-tshirt/2.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shirts/gigabyte-aorus-men-tshirt/3.webp",
                    "https://cdn.dummyjson.com/product-images/mens-shirts/gigabyte-aorus-men-tshirt/4.webp",
                ],
            },
            {
                "seller": seller2,
                "category": home,
                "title": "Matte Black Insulated Tumbler Cup",
                "slug": "aerobrew-espresso-drip-maker",
                "brand": "HomeCraft",
                "description": "Double-wall stainless aluminium insulated cup for hot coffee and iced beverages.",
                "avg_rating": Decimal("4.65"),
                "review_count": 78,
                "variants": [
                    {"sku": "HC-CUP-350", "attrs": {"capacity": "350ml", "color": "Matte Black"}, "mrp": Decimal("999.00"), "price": Decimal("649.00"), "stock": 45},
                    {"sku": "HC-CUP-500", "attrs": {"capacity": "500ml", "color": "Matte Black"}, "mrp": Decimal("1299.00"), "price": Decimal("849.00"), "stock": 30},
                ],
                "images": [
                    "https://cdn.dummyjson.com/product-images/kitchen-accessories/black-aluminium-cup/1.webp",
                    "https://cdn.dummyjson.com/product-images/kitchen-accessories/black-aluminium-cup/2.webp",
                ],
            },
        ]

        for item in demo_products:
            prod, _ = Product.objects.update_or_create(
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

            created_variants = []
            for v_data in item["variants"]:
                var, _ = ProductVariant.objects.update_or_create(
                    sku=v_data["sku"],
                    defaults={
                        "product": prod,
                        "attributes": v_data["attrs"],
                        "mrp": v_data["mrp"],
                        "selling_price": v_data["price"],
                        "is_active": True,
                    },
                )
                Inventory.objects.update_or_create(
                    variant=var,
                    defaults={"stock_on_hand": v_data["stock"], "stock_reserved": 0},
                )
                created_variants.append(var)

            # Replace gallery images cleanly with multi-angle relevant photos linked to variants
            prod.images.all().delete()
            for idx, img_url in enumerate(item["images"]):
                linked_var = created_variants[idx] if idx < len(created_variants) else None
                ProductImage.objects.create(
                    product=prod,
                    variant=linked_var,
                    image_url=img_url,
                    alt_text=f"{item['title']} - View {idx + 1}",
                    is_primary=(idx == 0),
                    sort_order=idx,
                )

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

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(demo_products)} multi-variant products with multi-image galleries."))
