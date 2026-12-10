"""Role-based access control permissions and store-scoping mixins."""

from rest_framework import permissions
from apps.stores.services import get_accessible_stores, resolve_store_for_request


class RolePermission(permissions.BasePermission):
    """
    Enforces role-based permissions defined on the view:
    - `allowed_roles`: roles allowed to read (GET/HEAD/OPTIONS) and write unless `write_roles` is set.
    - `write_roles`: optional stricter role list for mutating HTTP methods.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "account_status", "active") != "active":
            return False
        if user.is_super_admin:
            return True

        allowed_roles = getattr(view, "allowed_roles", None)
        write_roles = getattr(view, "write_roles", None)

        if request.method in permissions.SAFE_METHODS:
            if allowed_roles is None:
                return True
            return user.role_code in allowed_roles

        effective_write = write_roles if write_roles is not None else allowed_roles
        if effective_write is None:
            return True
        return user.role_code in effective_write


class IsSuperAdmin(permissions.BasePermission):
    """Allows access strictly to Super Admins."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.account_status == "active"
            and request.user.is_super_admin
        )


class StoreScopedMixin:
    """Filters queryset to accessible stores (and active store if requested)."""

    store_field = "store"

    def get_store_queryset(self, base_qs):
        stores = get_accessible_stores(self.request.user)
        qs = base_qs.filter(**{f"{self.store_field}__in": stores})
        store_id = self.request.query_params.get("store_id") or self.request.headers.get("X-Store-ID")
        if store_id:
            store = resolve_store_for_request(self.request, required=False)
            if store:
                qs = qs.filter(**{self.store_field: store})
        return qs
