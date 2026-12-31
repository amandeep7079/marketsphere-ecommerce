from decimal import Decimal
import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product
from apps.sellers.models import SellerProfile
from apps.users.models import AdminRole, User, UserAdminRole


@pytest.mark.django_db
class TestCatalogModule:
    def setup_method(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            email="admin@example.com", password="Password123!", full_name="Admin", role=User.Role.ADMIN
        )
        cat_role = AdminRole.objects.create(
            name="CatalogAdmin", permissions=["catalog.manage", "catalog.moderate"]
        )
        UserAdminRole.objects.create(user=self.admin, role=cat_role)

        self.seller_user_1 = User.objects.create_user(
            email="seller1@example.com", password="Password123!", full_name="Seller 1", role=User.Role.SELLER
        )
        self.seller_1 = SellerProfile.objects.create(
            user=self.seller_user_1,
            store_name="Alpha Tech",
            slug="alpha-tech",
            kyc_status=SellerProfile.KycStatus.APPROVED,
        )

        self.seller_user_2 = User.objects.create_user(
            email="seller2@example.com", password="Password123!", full_name="Seller 2", role=User.Role.SELLER
        )
        self.seller_2 = SellerProfile.objects.create(
            user=self.seller_user_2,
            store_name="Beta Goods",
            slug="beta-goods",
            kyc_status=SellerProfile.KycStatus.APPROVED,
        )

        self.unverified_seller_user = User.objects.create_user(
            email="pending@example.com", password="Password123!", full_name="Pending", role=User.Role.SELLER
        )
        SellerProfile.objects.create(
            user=self.unverified_seller_user,
            store_name="Pending Store",
            slug="pending-store",
            kyc_status=SellerProfile.KycStatus.PENDING,
        )

        self.root_cat = Category.objects.create(name="Electronics", slug="electronics")
        self.sub_cat = Category.objects.create(name="Smartphones", slug="smartphones", parent=self.root_cat)

    def test_category_permissions_and_tree(self):
        # Seller cannot create categories
        self.client.force_authenticate(user=self.seller_user_1)
        res = self.client.post("/api/v1/admin/categories/", {"name": "Books"}, format="json")
        assert res.status_code == status.HTTP_403_FORBIDDEN

        # Admin can create category & subcategory
        self.client.force_authenticate(user=self.admin)
        res = self.client.post("/api/v1/admin/categories/", {"name": "Books"}, format="json")
        assert res.status_code == status.HTTP_201_CREATED

        # Public tree returns root categories with nested children
        self.client.force_authenticate(user=None)
        tree_res = self.client.get("/api/v1/categories/")
        assert tree_res.status_code == status.HTTP_200_OK
        electronics = next(c for c in tree_res.data if c["slug"] == "electronics")
        assert electronics["children"][0]["slug"] == "smartphones"

    def test_unverified_seller_blocked_and_cross_seller_isolation(self):
        self.client.force_authenticate(user=self.unverified_seller_user)
        blocked = self.client.post(
            "/api/v1/seller/products/",
            {"title": "Illegal", "category": str(self.sub_cat.id), "description": "Test"},
            format="json",
        )
        assert blocked.status_code == status.HTTP_403_FORBIDDEN

        # Verified Seller 1 creates product
        self.client.force_authenticate(user=self.seller_user_1)
        created = self.client.post(
            "/api/v1/seller/products/",
            {
                "title": "Nova Phone",
                "category": str(self.sub_cat.id),
                "brand": "Nova",
                "description": "5G smartphone",
                "variants": [
                    {"sku": "NOVA-128", "mrp": "20000.00", "selling_price": "17999.00", "stock_on_hand": 15}
                ],
                "images": [{"image_url": "https://example.com/nova.jpg", "is_primary": True}],
            },
            format="json",
        )
        assert created.status_code == status.HTTP_201_CREATED
        product_id = created.data["id"]

        # Seller 2 cannot modify or view Seller 1's product in seller portal
        self.client.force_authenticate(user=self.seller_user_2)
        forbidden = self.client.patch(f"/api/v1/seller/products/{product_id}/", {"title": "Hijacked"}, format="json")
        assert forbidden.status_code == status.HTTP_404_NOT_FOUND

    def test_variant_pricing_validation(self):
        self.client.force_authenticate(user=self.seller_user_1)
        res = self.client.post(
            "/api/v1/seller/products/",
            {
                "title": "Bad Price Item",
                "category": str(self.sub_cat.id),
                "description": "Invalid pricing",
                "variants": [
                    {"sku": "BAD-1", "mrp": "500.00", "selling_price": "600.00", "stock_on_hand": 5}
                ],
            },
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_public_listing_search_filters_sorting_pagination_and_detail(self):
        self.client.force_authenticate(user=self.seller_user_1)
        p1 = self.client.post(
            "/api/v1/seller/products/",
            {
                "title": "Pro Laptop 14",
                "category": str(self.root_cat.id),
                "brand": "ZenTech",
                "description": "Ultrabook",
                "variants": [{"sku": "LP-14", "mrp": "80000.00", "selling_price": "65000.00", "stock_on_hand": 5}],
                "images": [{"image_url": "https://example.com/lp.jpg", "is_primary": True}],
            },
            format="json",
        ).data
        p2 = self.client.post(
            "/api/v1/seller/products/",
            {
                "title": "Budget Phone Mini",
                "category": str(self.sub_cat.id),
                "brand": "ZenTech",
                "description": "Compact phone",
                "variants": [{"sku": "BP-1", "mrp": "12000.00", "selling_price": "9999.00", "stock_on_hand": 0}],
            },
            format="json",
        ).data

        # Unapproved products are hidden from public listing
        self.client.force_authenticate(user=None)
        assert self.client.get("/api/v1/products/").data["count"] == 0

        # Admin approves both
        self.client.force_authenticate(user=self.admin)
        self.client.patch(
            f"/api/v1/admin/products/{p1['id']}/moderate/",
            {"approval_status": Product.ApprovalStatus.APPROVED},
            format="json",
        )
        self.client.patch(
            f"/api/v1/admin/products/{p2['id']}/moderate/",
            {"approval_status": Product.ApprovalStatus.APPROVED},
            format="json",
        )

        self.client.force_authenticate(user=None)
        # Filter by parent category includes subcategory items
        cat_res = self.client.get("/api/v1/products/?category=electronics&ordering=min_price")
        assert cat_res.status_code == status.HTTP_200_OK
        assert cat_res.data["count"] == 2
        assert Decimal(cat_res.data["results"][0]["min_price"]) == Decimal("9999.00")

        # In-stock filter excludes out-of-stock phone
        stock_res = self.client.get("/api/v1/products/?in_stock=true")
        assert stock_res.data["count"] == 1
        assert stock_res.data["results"][0]["slug"] == p1["slug"]

        # Search + price filter
        search_res = self.client.get("/api/v1/products/?search=Laptop&min_price=50000")
        assert search_res.data["count"] == 1

        # Detail endpoint by slug
        detail_res = self.client.get(f"/api/v1/products/{p1['slug']}/")
        assert detail_res.status_code == status.HTTP_200_OK
        assert detail_res.data["variants"][0]["available_stock"] == 5
        assert detail_res.data["seller_name"] == "Alpha Tech"
