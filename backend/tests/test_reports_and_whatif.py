"""Tests for reports (CSV/XLSX/PDF) and non-destructive What-If analysis."""

from decimal import Decimal
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.accounts.serializers import ensure_default_roles
from apps.products.models import Category, Product
from apps.sales.models import Sale, SaleItem
from apps.stores.models import Store


@pytest.mark.django_db
def test_reports_exports_and_whatif_simulation():
    roles = ensure_default_roles()
    store = Store.objects.create(code="REP-ST", name="Report Store")
    user = User.objects.create_user(
        username="rep_owner",
        email="rep_owner@local.test",
        password="Password#1234",
        role=roles[Role.STORE_OWNER],
        active_store=store,
    )
    user.assigned_stores.add(store)
    cat = Category.objects.create(name="Beverages", slug="beverages")
    prod = Product.objects.create(
        store=store,
        sku="TEA-01",
        name="Matcha Tin",
        category=cat,
        purchase_price=Decimal("10.00"),
        selling_price=Decimal("20.00"),
        current_stock=30,
    )
    sale = Sale.objects.create(
        store=store,
        invoice_number="INV-REP-01",
        sold_at=timezone.now(),
        subtotal=Decimal("100.00"),
        total_amount=Decimal("100.00"),
        total_cogs=Decimal("50.00"),
        gross_profit=Decimal("50.00"),
    )
    SaleItem.objects.create(
        sale=sale,
        product=prod,
        quantity=5,
        unit_selling_price=Decimal("20.00"),
        unit_purchase_price=Decimal("10.00"),
        line_subtotal=Decimal("100.00"),
        line_cogs=Decimal("50.00"),
        line_profit=Decimal("50.00"),
    )

    client = APIClient()
    client.force_authenticate(user=user)

    for fmt, ctype in [
        ("csv", "text/csv"),
        ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ("pdf", "application/pdf"),
    ]:
        res = client.get(f"/api/v1/reports/export/?type=profit&export={fmt}")
        assert res.status_code == 200
        assert ctype in res["Content-Type"]
        assert len(res.content) > 50

    sim_res = client.post(
        "/api/v1/profit/what-if/",
        {
            "product_id": prod.id,
            "price_change_percent": 10,
            "discount_percent": 0,
            "cost_change_percent": 0,
            "demand_elasticity": -1.0,
            "horizon_days": 30,
        },
        format="json",
    )
    assert sim_res.status_code == 200
    assert sim_res.data["baseline"]["projected_gross_profit"] == 50.0
    # Ensure real product price was not altered
    prod.refresh_from_db()
    assert prod.selling_price == Decimal("20.00")
