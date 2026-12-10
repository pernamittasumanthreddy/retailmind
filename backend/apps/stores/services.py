"""Helpers for store-scoped multi-tenant access."""

from rest_framework.exceptions import PermissionDenied, ValidationError
from .models import Store


def get_accessible_stores(user):
    """Return queryset of stores the authenticated user is permitted to access."""
    if not user or not user.is_authenticated:
        return Store.objects.none()
    if getattr(user, "is_super_admin", False):
        return Store.objects.all()
    return user.assigned_stores.filter(is_active=True)


def resolve_store_for_request(request, required: bool = True) -> Store | None:
    """Resolve the active store from query/header/user profile with permission check."""
    store_id = (
        request.query_params.get("store_id")
        or request.data.get("store")
        or request.data.get("store_id")
        or request.headers.get("X-Store-ID")
    )
    accessible = get_accessible_stores(request.user)

    if store_id:
        try:
            store_pk = int(store_id)
        except (TypeError, ValueError) as exc:
            raise ValidationError({"store_id": "Invalid store identifier."}) from exc
        store = accessible.filter(pk=store_pk).first()
        if not store:
            raise PermissionDenied("You do not have access to the requested store.")
        return store

    if getattr(request.user, "active_store_id", None):
        store = accessible.filter(pk=request.user.active_store_id).first()
        if store:
            return store

    store = accessible.first()
    if not store and required:
        raise ValidationError({"store": "No accessible store is assigned to your account."})
    return store
