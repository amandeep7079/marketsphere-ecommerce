import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.users.models import AdminRole, User, UserAdminRole


@pytest.mark.django_db
class TestAuthAndRBAC:
    def setup_method(self):
        self.client = APIClient()

    def test_customer_registration_creates_user_and_audit_log(self):
        url = reverse("auth-register")
        payload = {
            "email": "buyer@example.com",
            "full_name": "Test Buyer",
            "password": "StrongPassword123!",
            "role": "CUSTOMER",
        }
        res = self.client.post(url, payload, format="json")
        assert res.status_code == status.HTTP_201_CREATED
        assert res.data["user"]["role"] == User.Role.CUSTOMER
        assert "access" in res.data["tokens"]
        assert AuditLog.objects.filter(action="USER_REGISTERED", entity_type="User").exists()

    def test_cannot_register_as_admin(self):
        url = reverse("auth-register")
        payload = {
            "email": "hacker@example.com",
            "full_name": "Bad Actor",
            "password": "StrongPassword123!",
            "role": "ADMIN",
        }
        res = self.client.post(url, payload, format="json")
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_customer_address_isolation(self):
        user1 = User.objects.create_user(email="u1@example.com", password="Password123!", full_name="U1", role=User.Role.CUSTOMER)
        user2 = User.objects.create_user(email="u2@example.com", password="Password123!", full_name="U2", role=User.Role.CUSTOMER)
        self.client.force_authenticate(user=user1)
        create_res = self.client.post(
            "/api/v1/users/me/addresses/",
            {
                "label": "Home",
                "recipient_name": "U1",
                "phone": "9999999999",
                "line1": "123 Street",
                "city": "Bengaluru",
                "state": "KA",
                "postal_code": "560001",
                "is_default": True,
            },
            format="json",
        )
        assert create_res.status_code == status.HTTP_201_CREATED

        self.client.force_authenticate(user=user2)
        list_res = self.client.get("/api/v1/users/me/addresses/")
        assert list_res.status_code == status.HTTP_200_OK
        assert list_res.data["count"] == 0

    def test_admin_rbac_for_audit_logs(self):
        customer = User.objects.create_user(email="c@example.com", password="Password123!", full_name="Cust", role=User.Role.CUSTOMER)
        self.client.force_authenticate(user=customer)
        assert self.client.get("/api/v1/admin/audit-logs/").status_code == status.HTTP_403_FORBIDDEN

        admin_user = User.objects.create_user(email="a@example.com", password="Password123!", full_name="Ops", role=User.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)
        assert self.client.get("/api/v1/admin/audit-logs/").status_code == status.HTTP_403_FORBIDDEN

        role = AdminRole.objects.create(name="Auditor", permissions=["audit.view"])
        UserAdminRole.objects.create(user=admin_user, role=role)
        assert self.client.get("/api/v1/admin/audit-logs/").status_code == status.HTTP_200_OK
