"""Tests for CSV dataset validation, local ML training/evaluation, forecasting, and reorder math."""

from decimal import Decimal
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.accounts.serializers import ensure_default_roles
from apps.forecasting.models import ForecastResult, HistoricalSale, MLModelVersion
from apps.products.models import Product
from apps.recommendations.services import compute_product_recommendations
from apps.stores.models import Store
from apps.suppliers.models import PurchaseOrder, PurchaseOrderItem, Supplier


@pytest.mark.django_db
def test_csv_dataset_validation_and_deduplication():
    roles = ensure_default_roles()
    store = Store.objects.create(code="ML-ST", name="ML Test Store")
    user = User.objects.create_user(
        username="ml_owner",
        email="ml_owner@local.test",
        password="Password#1234",
        role=roles[Role.STORE_OWNER],
        active_store=store,
    )
    user.assigned_stores.add(store)
    client = APIClient()
    client.force_authenticate(user=user)

    csv_data = (
        "date,product_id,product_name,category,quantity_sold,unit_selling_price,unit_purchase_price\n"
        "2026-01-01,SKU-1,Olive Oil,Pantry,5,12.00,6.00\n"
        "2026-01-01,SKU-1,Olive Oil,Pantry,5,12.00,6.00\n"  # duplicate
        "bad-date,SKU-2,Invalid Item,Pantry,-2,10.00,5.00\n"  # invalid
    ).encode()

    upload = SimpleUploadedFile("sales.csv", csv_data, content_type="text/csv")
    up_res = client.post("/api/v1/forecasting/datasets/upload/", {"file": upload}, format="multipart")
    assert up_res.status_code == 201
    assert up_res.data["valid_rows"] == 1
    assert up_res.data["duplicate_rows"] == 1
    assert up_res.data["invalid_rows"] == 1

    ds_id = up_res.data["id"]
    conf_res = client.post(f"/api/v1/forecasting/datasets/{ds_id}/confirm/", {"sync_products": True}, format="json")
    assert conf_res.status_code == 200
    assert conf_res.data["imported_rows"] == 1
    assert HistoricalSale.objects.filter(store=store).count() == 1


@pytest.mark.django_db
def test_local_ml_training_forecast_and_reorder_formulas():
    roles = ensure_default_roles()
    store = Store.objects.create(code="FC-ST", name="Forecast Store")
    user = User.objects.create_user(
        username="fc_owner",
        email="fc_owner@local.test",
        password="Password#1234",
        role=roles[Role.STORE_OWNER],
        active_store=store,
    )
    user.assigned_stores.add(store)
    client = APIClient()
    client.force_authenticate(user=user)

    # Generate 45-day synthetic dataset and train all 4 models locally
    syn_res = client.post("/api/v1/forecasting/datasets/generate-synthetic/", {"days": 45}, format="json")
    assert syn_res.status_code == 201
    assert syn_res.data["imported_rows"] > 100

    train_res = client.post("/api/v1/forecasting/train/", {}, format="json")
    assert train_res.status_code == 201
    algos = {m["algorithm"] for m in train_res.data["models"]}
    assert {"linear_regression", "random_forest", "gradient_boosting", "hist_gradient_boosting"}.issubset(algos)
    assert MLModelVersion.objects.filter(store=store, is_active=True).count() == 1

    pred_res = client.post("/api/v1/forecasting/predict/", {"horizon_days": 14}, format="json")
    assert pred_res.status_code == 201 or pred_res.status_code == 200
    assert ForecastResult.objects.filter(store=store).exists()

    # Verify reorder calculation never yields negative and respects pending POs
    sup = Supplier.objects.create(store=store, code="SUP-1", name="Test Supplier", default_lead_time_days=4)
    prod = Product.objects.filter(store=store).first()
    prod.supplier = sup
    prod.current_stock = 5
    prod.minimum_stock = 10
    prod.save()

    po = PurchaseOrder.objects.create(
        store=store,
        supplier=sup,
        po_number="PO-TEST-1",
        status=PurchaseOrder.STATUS_ORDERED,
        order_date="2026-12-09",
    )
    PurchaseOrderItem.objects.create(
        purchase_order=po,
        product=prod,
        quantity_ordered=200,
        unit_cost=prod.purchase_price,
        line_total=Decimal("200") * prod.purchase_price,
    )

    recs = compute_product_recommendations(store, persist=True)
    for r in recs:
        assert r["suggested_reorder_qty"] >= 0
    matched = next(r for r in recs if r["product_id"] == prod.id)
    assert matched["pending_purchase_qty"] == 200
    assert matched["suggested_reorder_qty"] == 0  # covered by pending PO
