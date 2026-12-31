from rest_framework.permissions import BasePermission
from apps.users.models import User


class IsCustomer(BasePermission):
    """Allows access only to authenticated users with CUSTOMER role."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.CUSTOMER)


class IsSeller(BasePermission):
    """Allows access only to authenticated users with SELLER role."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.SELLER)


class IsVerifiedSeller(BasePermission):
    """Allows access only to authenticated SELLER users with an APPROVED SellerProfile."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated and request.user.role == User.Role.SELLER):
            return False
        profile = getattr(request.user, "seller_profile", None)
        return bool(profile and profile.kyc_status == "APPROVED")


class IsAdminUserRole(BasePermission):
    """Allows access only to authenticated users with ADMIN role."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.ADMIN)


class HasAdminPermission(BasePermission):
    """Checks granular RBAC permission code on Admin users (superusers bypass)."""

    def __init__(self, required_permission: str):
        self.required_permission = required_permission

    def __call__(self):
        return self

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.role == User.Role.ADMIN):
            return False
        if user.is_superuser:
            return True
        user_perms = set()
        for link in user.admin_roles.select_related("role").all():
            user_perms.update(link.role.permissions or [])
        return self.required_permission in user_perms
