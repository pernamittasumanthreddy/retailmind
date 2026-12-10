"""Tests for suppliers, purchase order receiving, alerts scan, and business overview KPIs."""

from decimal import Decimal
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.accounts.serializers import ensure_default_roles
from apps.products.models import Category, Product
from apps.stores.models import Store


@pytest.mark.django_db
def test_supplier_po_receive_and_overview_kpis():
    roles = ensure_default_roles()
    store = Store.objects.create(code="SUP-ST", name="Supply Store")
    owner = User.objects.create_user(
        username="sup_owner",
        email="sup_owner@local.test",
        password="Password#1234",
        role=roles[Role.STORE_OWNER],
        active_store=store,
    )
    owner.assigned_stores.add(store)
    cat = Category.objects.create(name="Produce", slug="produce")
    prod = Product.objects.create(
        store=store,
        sku="AVO-01",
        name="Hass Avocados",
        category=cat,
        purchase_price=Decimal("2.00"),
        selling_price=Decimal("5.00"),
        current_stock=4,
        minimum_stock=10,
        maximum_stock=100,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    sup_res = client.post(
        "/api/v1/suppliers/",
        {"code": "SUP-A", "name": "Greenvale", "default_lead_time_days": 3},
        format="json",
    )
    assert sup_res.status_code == 201
    sup_id = sup_res.data["id"]

    po_res = client.post(
        "/api/v1/suppliers/purchase-orders/",
        {
            "supplier": sup_id,
            "order_date": "2026-12-09",
            "items": [{"product": prod.id, "quantity_ordered": 20, "unit_cost": "2.00"}],
        },
        format="json",
    )
    assert po_res.status_code == 201
    po_id = po_res.data["id"]

    rec_res = client.post(f"/api/v1/suppliers/purchase-orders/{po_id}/receive/", {}, format="json")
    assert rec_res.status_code == 200
    assert rec_res.data["status"] == "received"

    prod.refresh_from_db()
    assert prod.current_stock == 24

    scan_res = client.post("/api/v1/notifications/scan/", {}, format="json")
    assert scan_res.status_code == 200

    ov_res = client.get("/api/v1/sales/overview/?range=30d")
    assert ov_res.status_code == 200
    assert ov_res.data["kpis"]["total_products"] == 1
    assert ov_res.data["kpis"]["total_inventory_value"] == 48.0
