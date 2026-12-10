"""Forecasting services bridging Django ORM and the local ML engine."""

from __future__ import annotations

import io
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
import pandas as pd
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.products.models import Category, Product
from apps.sales.models import SaleItem
from apps.stores.models import Store
from ml_engine.prediction.forecaster import generate_multi_horizon_forecasts
from ml_engine.preprocessing.cleaner import auto_detect_column_mapping, validate_and_clean_sales_df
from ml_engine.synthetic.generator import generate_synthetic_retail_sales
from ml_engine.training.trainer import train_and_evaluate_models
from .models import ForecastResult, HistoricalSale, MLModelVersion, UploadedDataset


def parse_uploaded_csv(
    *,
    store: Store,
    file_name: str,
    raw_csv_text: str,
    user=None,
    dataset_name: str | None = None,
    column_mapping: dict | None = None,
    is_synthetic: bool = False,
) -> UploadedDataset:
    """Validate an uploaded CSV file and save preview + validation report."""
    raw_df = pd.read_csv(io.StringIO(raw_csv_text))
    mapping = column_mapping or auto_detect_column_mapping(list(raw_df.columns))
    clean_df, summary = validate_and_clean_sales_df(raw_df, mapping)

    dataset = UploadedDataset.objects.create(
        store=store,
        name=dataset_name or file_name,
        file_name=file_name,
        status=UploadedDataset.STATUS_VALIDATED if summary.valid_rows > 0 else UploadedDataset.STATUS_FAILED,
        is_synthetic=is_synthetic,
        total_rows=summary.total_rows,
        valid_rows=summary.valid_rows,
        invalid_rows=summary.invalid_rows,
        duplicate_rows=summary.duplicate_rows,
        column_mapping=mapping,
        validation_report={
            "detected_columns": list(raw_df.columns),
            "missing_values": summary.missing_values,
            "invalid_records": summary.invalid_records,
            "preview_rows": summary.preview_rows,
        },
        raw_csv_text=raw_csv_text,
        uploaded_by=user if (user and getattr(user, "is_authenticated", False)) else None,
    )
    return dataset


@transaction.atomic
def confirm_dataset_import(dataset: UploadedDataset, sync_products: bool = True) -> dict:
    """Import validated rows from an UploadedDataset into HistoricalSale (idempotent)."""
    raw_df = pd.read_csv(io.StringIO(dataset.raw_csv_text))
    clean_df, _ = validate_and_clean_sales_df(raw_df, dataset.column_mapping)
    if clean_df.empty:
        return {"imported_rows": 0, "skipped_duplicates": 0}

    existing_hashes = set(
        HistoricalSale.objects.filter(store=dataset.store).values_list("record_hash", flat=True)
    )
    products_by_sku = {p.sku: p for p in Product.objects.filter(store=dataset.store)}

    to_create = []
    skipped = 0
    for _, row in clean_df.iterrows():
        r_hash = row["record_hash"]
        if r_hash in existing_hashes:
            skipped += 1
            continue
        existing_hashes.add(r_hash)

        sku = row["product_id"]
        product = products_by_sku.get(sku)
        if not product and sync_products:
            cat_name = row["category"]
            cat, _ = Category.objects.get_or_create(
                name=cat_name,
                defaults={"slug": slugify(cat_name) or "general"},
            )
            product = Product.objects.create(
                store=dataset.store,
                sku=sku,
                name=row["product_name"],
                category=cat,
                purchase_price=Decimal(str(row["unit_purchase_price"])),
                selling_price=Decimal(str(row["unit_selling_price"])),
                current_stock=50,
                minimum_stock=12,
                maximum_stock=180,
                is_synthetic=dataset.is_synthetic,
            )
            products_by_sku[sku] = product

        to_create.append(
            HistoricalSale(
                store=dataset.store,
                dataset=dataset,
                product=product,
                external_product_id=sku,
                product_name=row["product_name"],
                category_name=row["category"],
                sale_date=row["date"],
                quantity_sold=int(row["quantity_sold"]),
                unit_selling_price=Decimal(str(row["unit_selling_price"])),
                unit_purchase_price=Decimal(str(row["unit_purchase_price"])),
                discount_amount=Decimal(str(row["discount"])),
                is_promotion=bool(row["is_promotion"]),
                is_holiday=bool(row["is_holiday"]),
                is_synthetic=dataset.is_synthetic,
                record_hash=r_hash,
            )
        )

    HistoricalSale.objects.bulk_create(to_create, batch_size=500)
    dataset.status = UploadedDataset.STATUS_IMPORTED
    dataset.imported_at = timezone.now()
    dataset.save(update_fields=["status", "imported_at"])

    return {"imported_rows": len(to_create), "skipped_duplicates": skipped}


def generate_and_import_synthetic_dataset(store: Store, days: int = 120, user=None) -> dict:
    """Generate realistic synthetic retail dataset, validate, and import it cleanly."""
    df = generate_synthetic_retail_sales(days=days, store_code=store.code)
    csv_text = df.to_csv(index=False)
    dataset = parse_uploaded_csv(
        store=store,
        file_name=f"synthetic_retail_{store.code}_{days}d.csv",
        raw_csv_text=csv_text,
        user=user,
        dataset_name=f"Synthetic Retail Demo Dataset ({days} days)",
        is_synthetic=True,
    )
    import_stats = confirm_dataset_import(dataset, sync_products=True)
    return {"dataset": dataset, **import_stats}


def build_store_training_dataframe(store: Store) -> pd.DataFrame:
    """Combine HistoricalSale records and live POS SaleItem records for ML training."""
    rows = []

    hist_qs = HistoricalSale.objects.filter(store=store).values(
        "external_product_id",
        "product_name",
        "category_name",
        "sale_date",
        "quantity_sold",
        "unit_selling_price",
        "unit_purchase_price",
        "discount_amount",
        "is_promotion",
        "is_holiday",
    )
    for h in hist_qs:
        rows.append(
            {
                "product_key": h["external_product_id"],
                "product_name": h["product_name"],
                "category_name": h["category_name"],
                "sale_date": h["sale_date"],
                "quantity_sold": int(h["quantity_sold"]),
                "unit_selling_price": float(h["unit_selling_price"]),
                "unit_purchase_price": float(h["unit_purchase_price"]),
                "discount_amount": float(h["discount_amount"]),
                "is_promotion": bool(h["is_promotion"]),
                "is_holiday": bool(h["is_holiday"]),
            }
        )

    live_items = SaleItem.objects.filter(sale__store=store).select_related("sale", "product__category")
    for item in live_items:
        rows.append(
            {
                "product_key": item.product.sku,
                "product_name": item.product.name,
                "category_name": item.product.category.name,
                "sale_date": item.sale.sold_at.date(),
                "quantity_sold": int(item.quantity),
                "unit_selling_price": float(item.unit_selling_price),
                "unit_purchase_price": float(item.unit_purchase_price),
                "discount_amount": float(item.discount_amount),
                "is_promotion": float(item.discount_amount) > 0,
                "is_holiday": False,
            }
        )

    return pd.DataFrame(rows)


def train_store_forecasting_models(store: Store, user=None) -> list[MLModelVersion]:
    """Train all 4 regressors + movement classifier and persist MLModelVersion entries."""
    df = build_store_training_dataframe(store)
    results, classifier_meta = train_and_evaluate_models(
        records_df=df,
        artifacts_dir=settings.ML_ARTIFACTS_DIR,
        store_tag=f"store_{store.id}",
    )

    # Deactivate prior models for this store
    MLModelVersion.objects.filter(store=store).update(is_active=False)
    version_tag = f"v{datetime.now(dt_timezone.utc).strftime('%Y%m%d.%H%M')}"
    created_models: list[MLModelVersion] = []

    for res in results:
        mv = MLModelVersion.objects.create(
            store=store,
            model_name=res.model_name,
            algorithm=res.algorithm,
            version_tag=version_tag,
            artifact_path=res.artifact_path,
            feature_columns=[],
            hyperparameters=res.hyperparameters,
            mae=res.metrics["mae"],
            rmse=res.metrics["rmse"],
            r2_score=res.metrics["r2_score"],
            wape=res.metrics["wape"],
            training_rows=res.training_rows,
            test_rows=res.test_rows,
            validation_series=res.validation_actual_vs_pred,
            is_active=res.is_best,
            trained_by=user if (user and getattr(user, "is_authenticated", False)) else None,
        )
        created_models.append(mv)

    if classifier_meta:
        MLModelVersion.objects.create(
            store=store,
            model_name=classifier_meta["model_name"],
            algorithm="movement_classifier",
            version_tag=version_tag,
            artifact_path=classifier_meta["artifact_path"],
            r2_score=classifier_meta["accuracy"],
            training_rows=classifier_meta["training_rows"],
            is_active=False,
            trained_by=user if (user and getattr(user, "is_authenticated", False)) else None,
        )

    return created_models


@transaction.atomic
def generate_store_forecasts(store: Store, model_version: MLModelVersion | None = None, horizon_days: int = 30) -> list[ForecastResult]:
    """Generate and persist 30-day forecasts using the active (or selected) model version."""
    mv = model_version or MLModelVersion.objects.filter(
        store=store,
        is_active=True,
    ).exclude(algorithm="movement_classifier").first()

    if not mv:
        raise ValueError("No trained forecasting model found for this store. Train models first.")

    df = build_store_training_dataframe(store)
    if df.empty:
        raise ValueError("No historical or live sales data available for forecasting.")

    raw_forecasts = generate_multi_horizon_forecasts(
        artifact_path=mv.artifact_path,
        records_df=df,
        horizon_days=horizon_days,
    )

    products_by_sku = {p.sku: p for p in Product.objects.filter(store=store)}
    ForecastResult.objects.filter(store=store, model_version=mv).delete()

    to_create = []
    for f in raw_forecasts:
        prod = products_by_sku.get(f["product_key"])
        to_create.append(
            ForecastResult(
                store=store,
                product=prod,
                product_key=f["product_key"],
                product_name=f["product_name"],
                category_name=f["category_name"],
                model_version=mv,
                forecast_date=f["forecast_date"],
                horizon_days=f["horizon_days"],
                predicted_quantity=f["predicted_quantity"],
                lower_bound=f["lower_bound"],
                upper_bound=f["upper_bound"],
                uncertainty_note=f["uncertainty_note"],
                predicted_revenue=Decimal(str(f["predicted_revenue"])),
                predicted_profit=Decimal(str(f["predicted_profit"])),
            )
        )

    return ForecastResult.objects.bulk_create(to_create, batch_size=500)
