import re
import pytest
from django.core import mail
from rest_framework import status
from rest_framework.test import APIClient

from apps.users.models import CustomerProfile, User


@pytest.mark.django_db
class TestCustomerAuthenticationWorkflows:
    def setup_method(self):
        self.client = APIClient()

    def test_register_sends_verification_and_creates_customer_profile(self):
        res = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "alice@example.com",
                "full_name": "Alice Buyer",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
                "role": "CUSTOMER",
            },
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        user = User.objects.get(email="alice@example.com")
        assert CustomerProfile.objects.filter(user=user).exists()
        assert user.is_verified is False
        assert len(mail.outbox) == 1

        match = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[0].body)
        assert match is not None
        uid, token = match.group(1), match.group(2)

        verify_res = self.client.post("/api/v1/auth/verify-email/", {"uid": uid, "token": token}, format="json")
        assert verify_res.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.is_verified is True

        # Single-use token: replay must fail
        replay_res = self.client.post("/api/v1/auth/verify-email/", {"uid": uid, "token": token}, format="json")
        assert replay_res.status_code == status.HTTP_400_BAD_REQUEST

    def test_login_refresh_and_logout_blacklists_token(self):
        User.objects.create_user(
            email="bob@example.com", password="StrongPassword123!", full_name="Bob", role=User.Role.CUSTOMER
        )
        login_res = self.client.post(
            "/api/v1/auth/login/",
            {"email": "bob@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        assert login_res.status_code == status.HTTP_200_OK
        access = login_res.data["access"]
        refresh = login_res.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout_res = self.client.post("/api/v1/auth/logout/", {"refresh": refresh}, format="json")
        assert logout_res.status_code == status.HTTP_204_NO_CONTENT

        # Blacklisted refresh token cannot be reused
        refresh_res = self.client.post("/api/v1/auth/token/refresh/", {"refresh": refresh}, format="json")
        assert refresh_res.status_code == status.HTTP_401_UNAUTHORIZED

    def test_forgot_password_and_reset_flow(self):
        User.objects.create_user(
            email="carol@example.com", password="OldPassword123!", full_name="Carol", role=User.Role.CUSTOMER
        )
        # Non-existent email still returns 200 to prevent enumeration
        unknown_res = self.client.post("/api/v1/auth/forgot-password/", {"email": "nobody@example.com"}, format="json")
        assert unknown_res.status_code == status.HTTP_200_OK
        assert len(mail.outbox) == 0

        forgot_res = self.client.post("/api/v1/auth/forgot-password/", {"email": "carol@example.com"}, format="json")
        assert forgot_res.status_code == status.HTTP_200_OK
        assert len(mail.outbox) == 1

        match = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[0].body)
        uid, token = match.group(1), match.group(2)

        reset_res = self.client.post(
            "/api/v1/auth/reset-password/",
            {
                "uid": uid,
                "token": token,
                "new_password": "NewStrongPassword123!",
                "confirm_password": "NewStrongPassword123!",
            },
            format="json",
        )
        assert reset_res.status_code == status.HTTP_200_OK

        # Old password fails, new password succeeds
        assert (
            self.client.post(
                "/api/v1/auth/login/", {"email": "carol@example.com", "password": "OldPassword123!"}, format="json"
            ).status_code
            == status.HTTP_401_UNAUTHORIZED
        )
        assert (
            self.client.post(
                "/api/v1/auth/login/",
                {"email": "carol@example.com", "password": "NewStrongPassword123!"},
                format="json",
            ).status_code
            == status.HTTP_200_OK
        )

    def test_customer_profile_protected_and_updatable(self):
        assert self.client.get("/api/v1/users/me/").status_code == status.HTTP_401_UNAUTHORIZED

        user = User.objects.create_user(
            email="dave@example.com", password="StrongPassword123!", full_name="Dave", role=User.Role.CUSTOMER
        )
        CustomerProfile.objects.create(user=user)
        self.client.force_authenticate(user=user)

        patch_res = self.client.patch(
            "/api/v1/users/me/",
            {
                "full_name": "Dave Updated",
                "customer_profile": {"gender": "MALE", "marketing_opt_in": True},
            },
            format="json",
        )
        assert patch_res.status_code == status.HTTP_200_OK
        assert patch_res.data["full_name"] == "Dave Updated"
        assert patch_res.data["customer_profile"]["gender"] == "MALE"
        assert patch_res.data["customer_profile"]["marketing_opt_in"] is True
