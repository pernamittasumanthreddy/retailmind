"""Tests for authentication, local password reset, RBAC permissions, and store scoping."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import LoginActivity, Role, User
from apps.accounts.serializers import ensure_default_roles
from apps.stores.models import Store


@pytest.mark.django_db
def test_register_login_and_local_password_reset():
    client = APIClient()
    ensure_default_roles()

    reg_res = client.post(
        "/api/v1/auth/register/",
        {
            "email": "claire@artisanmarket.local",
            "password": "StrongPassword#2026",
            "first_name": "Claire",
            "last_name": "Mercer",
            "role_code": "store_owner",
            "store_name": "Artisan Market",
        },
        format="json",
    )
    assert reg_res.status_code == 201
    assert reg_res.data["user"]["role_code"] == "store_owner"
    assert reg_res.data["user"]["active_store_detail"]["name"] == "Artisan Market"

    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "claire@artisanmarket.local", "password": "StrongPassword#2026"},
        format="json",
    )
    assert login_res.status_code == 200
    assert "access" in login_res.data["tokens"]
    assert LoginActivity.objects.filter(email_attempted="claire@artisanmarket.local", success=True).exists()

    # Request local password reset
    reset_req = client.post(
        "/api/v1/auth/password-reset/request/",
        {"email": "claire@artisanmarket.local"},
        format="json",
    )
    assert reset_req.status_code == 200
    token = reset_req.data["local_reset_token"]

    reset_confirm = client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"token": token, "new_password": "NewStrongPassword#2026"},
        format="json",
    )
    assert reset_confirm.status_code == 200

    re_login = client.post(
        "/api/v1/auth/login/",
        {"email": "claire@artisanmarket.local", "password": "NewStrongPassword#2026"},
        format="json",
    )
    assert re_login.status_code == 200


@pytest.mark.django_db
def test_rbac_and_store_isolation():
    roles = ensure_default_roles()
    store_a = Store.objects.create(code="STR-A", name="Store Alpha")
    store_b = Store.objects.create(code="STR-B", name="Store Beta")

    analyst = User.objects.create_user(
        username="analyst_a",
        email="analyst_a@local.test",
        password="Password#1234",
        role=roles[Role.SALES_ANALYST],
        active_store=store_a,
    )
    analyst.assigned_stores.add(store_a)

    client = APIClient()
    client.force_authenticate(user=analyst)

    # Sales analyst cannot create products
    res_prod = client.post(
        "/api/v1/products/",
        {"sku": "SKU-1", "name": "Test Item", "purchase_price": "5.00", "selling_price": "10.00"},
        format="json",
    )
    assert res_prod.status_code == 403

    # Sales analyst cannot access admin user management
    res_users = client.get("/api/v1/auth/users/")
    assert res_users.status_code == 403

    # Sales analyst cannot query unassigned store B
    res_store_b = client.get(f"/api/v1/sales/overview/?store_id={store_b.id}")
    assert res_store_b.status_code == 403
