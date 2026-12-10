"""Tests for product CRUD, CSV import, atomic sales checkout, gross profit, and inventory ledger."""

from decimal import Decimal
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.accounts.serializers import ensure_default_roles
from apps.inventory.models import InventoryTransaction
from apps.products.models import Category, Product
from apps.stores.models import Store


@pytest.fixture
def owner_client():
    roles = ensure_default_roles()
    store = Store.objects.create(code="TEST-ST", name="Test Store", tax_rate_percent=Decimal("10.00"))
    owner = User.objects.create_user(
        username="owner_test",
        email="owner@test.local",
        password="Password#1234",
        role=roles[Role.STORE_OWNER],
        active_store=store,
    )
    owner.assigned_stores.add(store)
    cat = Category.objects.create(name="Pantry", slug="pantry")
    client = APIClient()
    client.force_authenticate(user=owner)
    return client, store, cat


@pytest.mark.django_db
def test_product_crud_and_csv_import(owner_client):
    client, store, cat = owner_client

    create_res = client.post(
        "/api/v1/products/",
        {
            "sku": "OIL-01",
            "name": "Olive Oil",
            "category": cat.id,
            "purchase_price": "6.00",
            "selling_price": "12.00",
            "current_stock": 40,
            "minimum_stock": 10,
            "maximum_stock": 100,
        },
        format="json",
    )
    assert create_res.status_code == 201
    assert create_res.data["gross_margin_percent"] == 50.0

    csv_content = (
        "sku,name,category,brand,purchase_price,selling_price,current_stock,minimum_stock,maximum_stock\n"
        "HON-01,Raw Honey,Pantry,Apiary,4.00,10.00,25,8,80\n"
    ).encode()
    upload = SimpleUploadedFile("products.csv", csv_content, content_type="text/csv")
    imp_res = client.post("/api/v1/products/import-csv/", {"file": upload}, format="multipart")
    assert imp_res.status_code == 200
    assert imp_res.data["created_count"] == 1
    assert Product.objects.filter(store=store, sku="HON-01").exists()


@pytest.mark.django_db
def test_sales_checkout_profit_and_stock_validation(owner_client):
    client, store, cat = owner_client
    product = Product.objects.create(
        store=store,
        sku="COF-01",
        name="Arabica Coffee",
        category=cat,
        purchase_price=Decimal("5.00"),
        selling_price=Decimal("15.00"),
        current_stock=20,
        minimum_stock=5,
        maximum_stock=60,
    )

    # Attempt oversell -> must fail atomically without touching stock
    fail_res = client.post(
        "/api/v1/sales/",
        {"items": [{"product": product.id, "quantity": 25}]},
        format="json",
    )
    assert fail_res.status_code == 400
    product.refresh_from_db()
    assert product.current_stock == 20

    # Valid sale of 4 units with $5 discount and 10% store tax
    # Subtotal = 4 * 15 = 60.00; Net revenue = 60 - 5 = 55.00; Tax = 5.50; Total = 60.50
    # COGS = 4 * 5 = 20.00; Gross profit = 55.00 - 20.00 = 35.00
    sale_res = client.post(
        "/api/v1/sales/",
        {
            "customer_name": "Jane Doe",
            "discount_amount": "5.00",
            "items": [{"product": product.id, "quantity": 4}],
        },
        format="json",
    )
    assert sale_res.status_code == 201
    assert Decimal(sale_res.data["subtotal"]) == Decimal("60.00")
    assert Decimal(sale_res.data["tax_amount"]) == Decimal("5.50")
    assert Decimal(sale_res.data["total_amount"]) == Decimal("60.50")
    assert Decimal(sale_res.data["total_cogs"]) == Decimal("20.00")
    assert Decimal(sale_res.data["gross_profit"]) == Decimal("35.00")

    product.refresh_from_db()
    assert product.current_stock == 16
    assert InventoryTransaction.objects.filter(product=product, transaction_type="sale", quantity_delta=-4).exists()


@pytest.mark.django_db
def test_inventory_reconciliation_and_stock_movements(owner_client):
    client, store, cat = owner_client
    product = Product.objects.create(
        store=store,
        sku="MILK-01",
        name="Whole Milk",
        category=cat,
        purchase_price=Decimal("1.50"),
        selling_price=Decimal("3.00"),
        current_stock=30,
        minimum_stock=10,
        maximum_stock=80,
    )

    in_res = client.post("/api/v1/inventory/stock-in/", {"product": product.id, "quantity": 10}, format="json")
    assert in_res.status_code == 201
    assert in_res.data["stock_after"] == 40

    rec_res = client.post(
        "/api/v1/inventory/reconcile/",
        {"product": product.id, "counted_quantity": 36, "reason": "Cycle count"},
        format="json",
    )
    assert rec_res.status_code == 201
    assert rec_res.data["variance"] == -4
    product.refresh_from_db()
    assert product.current_stock == 36
