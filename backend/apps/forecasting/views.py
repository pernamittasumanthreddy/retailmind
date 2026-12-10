"""Forecasting & dataset API views."""

import json
import pandas as pd
from django.db.models import Sum
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission, StoreScopedMixin
from apps.audit.services import record_audit_log
from apps.stores.services import resolve_store_for_request
from .models import ForecastResult, MLModelVersion, UploadedDataset
from .serializers import ForecastResultSerializer, MLModelVersionSerializer, UploadedDatasetSerializer
from .services import (
    build_store_training_dataframe,
    confirm_dataset_import,
    generate_and_import_synthetic_dataset,
    generate_store_forecasts,
    parse_uploaded_csv,
    train_store_forecasting_models,
)


class UploadedDatasetViewSet(StoreScopedMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = UploadedDatasetSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner", "sales_analyst"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return self.get_store_queryset(UploadedDataset.objects.select_related("uploaded_by", "store"))

    @action(detail=False, methods=["post"], url_path="upload")
    def upload_csv(self, request):
        csv_file = request.FILES.get("file")
        if not csv_file:
            return Response({"detail": "CSV file required under field 'file'."}, status=status.HTTP_400_BAD_REQUEST)
        store = resolve_store_for_request(request)
        raw_text = csv_file.read().decode("utf-8-sig")
        mapping_raw = request.data.get("column_mapping")
        mapping = None
        if mapping_raw:
            mapping = json.loads(mapping_raw) if isinstance(mapping_raw, str) else mapping_raw

        dataset = parse_uploaded_csv(
            store=store,
            file_name=csv_file.name,
            raw_csv_text=raw_text,
            user=request.user,
            dataset_name=request.data.get("name") or csv_file.name,
            column_mapping=mapping,
        )
        return Response(UploadedDatasetSerializer(dataset).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="remap")
    def remap_columns(self, request, pk=None):
        dataset = self.get_object()
        mapping = request.data.get("column_mapping")
        if not isinstance(mapping, dict):
            return Response({"detail": "column_mapping object required."}, status=status.HTTP_400_BAD_REQUEST)
        from ml_engine.preprocessing.cleaner import validate_and_clean_sales_df
        import io

        raw_df = pd.read_csv(io.StringIO(dataset.raw_csv_text))
        _, summary = validate_and_clean_sales_df(raw_df, mapping)
        dataset.column_mapping = mapping
        dataset.total_rows = summary.total_rows
        dataset.valid_rows = summary.valid_rows
        dataset.invalid_rows = summary.invalid_rows
        dataset.duplicate_rows = summary.duplicate_rows
        dataset.status = UploadedDataset.STATUS_VALIDATED if summary.valid_rows > 0 else UploadedDataset.STATUS_FAILED
        dataset.validation_report = {
            "detected_columns": list(raw_df.columns),
            "missing_values": summary.missing_values,
            "invalid_records": summary.invalid_records,
            "preview_rows": summary.preview_rows,
        }
        dataset.save()
        return Response(UploadedDatasetSerializer(dataset).data)

    @action(detail=True, methods=["post"], url_path="confirm")
    def confirm_import(self, request, pk=None):
        dataset = self.get_object()
        sync_products = str(request.data.get("sync_products", "true")).lower() in ("1", "true", "yes")
        stats = confirm_dataset_import(dataset, sync_products=sync_products)
        record_audit_log(
            actor=request.user,
            store=dataset.store,
            action="DATASET_IMPORTED",
            resource_type="UploadedDataset",
            resource_id=dataset.id,
            summary=f"Imported dataset {dataset.file_name}: {stats['imported_rows']} rows",
            request=request,
        )
        return Response({"dataset": UploadedDatasetSerializer(dataset).data, **stats})

    @action(detail=False, methods=["post"], url_path="generate-synthetic")
    def generate_synthetic(self, request):
        store = resolve_store_for_request(request)
        days = int(request.data.get("days", 120))
        days = max(30, min(days, 365))
        res = generate_and_import_synthetic_dataset(store=store, days=days, user=request.user)
        record_audit_log(
            actor=request.user,
            store=store,
            action="SYNTHETIC_DATASET_GENERATED",
            resource_type="UploadedDataset",
            resource_id=res["dataset"].id,
            summary=f"Generated synthetic retail demo dataset ({days} days, {res['imported_rows']} rows)",
            request=request,
        )
        return Response(
            {
                "dataset": UploadedDatasetSerializer(res["dataset"]).data,
                "imported_rows": res["imported_rows"],
                "skipped_duplicates": res["skipped_duplicates"],
            },
            status=status.HTTP_201_CREATED,
        )


class MLModelVersionViewSet(StoreScopedMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = MLModelVersionSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get_queryset(self):
        return self.get_store_queryset(MLModelVersion.objects.select_related("trained_by", "store"))

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        mv = self.get_object()
        if mv.algorithm == "movement_classifier":
            return Response(
                {"detail": "Movement classifier cannot be activated as the primary demand regressor."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        MLModelVersion.objects.filter(store=mv.store).exclude(algorithm="movement_classifier").update(is_active=False)
        mv.is_active = True
        mv.save(update_fields=["is_active"])
        return Response(MLModelVersionSerializer(mv).data)


class TrainForecastModelsView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "sales_analyst"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ml_train"

    def post(self, request):
        store = resolve_store_for_request(request)
        try:
            models = train_store_forecasting_models(store=store, user=request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        record_audit_log(
            actor=request.user,
            store=store,
            action="ML_MODELS_TRAINED",
            resource_type="MLModelVersion",
            summary=f"Trained {len(models)} local ML forecasting models for {store.name}",
            request=request,
        )
        return Response({"models": MLModelVersionSerializer(models, many=True).data}, status=status.HTTP_201_CREATED)


class GenerateForecastView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def post(self, request):
        store = resolve_store_for_request(request)
        horizon_days = int(request.data.get("horizon_days", 30))
        horizon_days = max(7, min(horizon_days, 60))
        model_id = request.data.get("model_version_id")
        mv = MLModelVersion.objects.filter(pk=model_id, store=store).first() if model_id else None

        try:
            forecasts = generate_store_forecasts(store=store, model_version=mv, horizon_days=horizon_days)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        record_audit_log(
            actor=request.user,
            store=store,
            action="FORECASTS_GENERATED",
            resource_type="ForecastResult",
            summary=f"Generated {len(forecasts)} product-day forecast rows ({horizon_days}d horizon)",
            request=request,
        )
        return Response({"generated_count": len(forecasts), "horizon_days": horizon_days})


class ForecastSummaryView(APIView):
    """Return 7-day & 30-day forecasts, product-wise, category-wise, and actual-vs-predicted views."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request)
        horizon = int(request.query_params.get("horizon", 30))
        product_key = request.query_params.get("product_key")
        category = request.query_params.get("category")

        active_model = (
            MLModelVersion.objects.filter(store=store, is_active=True)
            .exclude(algorithm="movement_classifier")
            .first()
        )
        if not active_model:
            return Response(
                {
                    "active_model": None,
                    "daily_forecast": [],
                    "product_forecasts": [],
                    "category_forecasts": [],
                    "actual_vs_predicted": [],
                }
            )

        qs = ForecastResult.objects.filter(store=store, model_version=active_model, horizon_days__lte=horizon)
        if product_key:
            qs = qs.filter(product_key=product_key)
        if category:
            qs = qs.filter(category_name=category)

        daily_agg = list(
            qs.values("forecast_date")
            .annotate(
                predicted_quantity=Sum("predicted_quantity"),
                lower_bound=Sum("lower_bound"),
                upper_bound=Sum("upper_bound"),
                predicted_revenue=Sum("predicted_revenue"),
                predicted_profit=Sum("predicted_profit"),
            )
            .order_by("forecast_date")
        )
        daily_forecast = [
            {
                "date": r["forecast_date"].isoformat(),
                "predicted_quantity": round(float(r["predicted_quantity"] or 0), 2),
                "lower_bound": round(float(r["lower_bound"] or 0), 2),
                "upper_bound": round(float(r["upper_bound"] or 0), 2),
                "predicted_revenue": round(float(r["predicted_revenue"] or 0), 2),
                "predicted_profit": round(float(r["predicted_profit"] or 0), 2),
            }
            for r in daily_agg
        ]

        product_agg = list(
            qs.values("product_key", "product_name", "category_name", "product__current_stock")
            .annotate(
                predicted_units=Sum("predicted_quantity"),
                lower_units=Sum("lower_bound"),
                upper_units=Sum("upper_bound"),
                predicted_revenue=Sum("predicted_revenue"),
                predicted_profit=Sum("predicted_profit"),
            )
            .order_by("-predicted_units")
        )
        product_forecasts = [
            {
                "product_key": r["product_key"],
                "product_name": r["product_name"],
                "category_name": r["category_name"],
                "current_stock": r["product__current_stock"] or 0,
                "predicted_units": round(float(r["predicted_units"] or 0), 1),
                "lower_units": round(float(r["lower_units"] or 0), 1),
                "upper_units": round(float(r["upper_units"] or 0), 1),
                "predicted_revenue": round(float(r["predicted_revenue"] or 0), 2),
                "predicted_profit": round(float(r["predicted_profit"] or 0), 2),
            }
            for r in product_agg
        ]

        cat_agg = list(
            qs.values("category_name")
            .annotate(
                predicted_units=Sum("predicted_quantity"),
                predicted_revenue=Sum("predicted_revenue"),
                predicted_profit=Sum("predicted_profit"),
            )
            .order_by("-predicted_revenue")
        )
        category_forecasts = [
            {
                "category_name": r["category_name"],
                "predicted_units": round(float(r["predicted_units"] or 0), 1),
                "predicted_revenue": round(float(r["predicted_revenue"] or 0), 2),
                "predicted_profit": round(float(r["predicted_profit"] or 0), 2),
            }
            for r in cat_agg
        ]

        return Response(
            {
                "active_model": MLModelVersionSerializer(active_model).data,
                "horizon": horizon,
                "daily_forecast": daily_forecast,
                "product_forecasts": product_forecasts,
                "category_forecasts": category_forecasts,
                "actual_vs_predicted": active_model.validation_series,
                "forecasts_sample": ForecastResultSerializer(qs[:60], many=True).data,
            }
        )


class SeasonalAnalysisView(APIView):
    """Compute day-of-week and monthly seasonal demand patterns from real store data."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request)
        df = build_store_training_dataframe(store)
        if df.empty:
            return Response({"day_of_week": [], "monthly": [], "product_comparison": []})

        df["sale_date"] = pd.to_datetime(df["sale_date"])
        df["dow_idx"] = df["sale_date"].dt.dayofweek
        df["dow_name"] = df["sale_date"].dt.day_name()
        df["month_idx"] = df["sale_date"].dt.month
        df["month_name"] = df["sale_date"].dt.strftime("%b")

        dow_df = (
            df.groupby(["dow_idx", "dow_name"], as_index=False)["quantity_sold"]
            .mean()
            .sort_values("dow_idx")
        )
        overall_mean = max(0.01, float(df["quantity_sold"].mean()))
        dow_series = [
            {
                "day": r["dow_name"][:3],
                "avg_units": round(float(r["quantity_sold"]), 2),
                "seasonal_index": round(float(r["quantity_sold"]) / overall_mean, 2),
            }
            for _, r in dow_df.iterrows()
        ]

        month_df = (
            df.groupby(["month_idx", "month_name"], as_index=False)["quantity_sold"]
            .sum()
            .sort_values("month_idx")
        )
        month_series = [
            {
                "month": r["month_name"],
                "total_units": int(r["quantity_sold"]),
            }
            for _, r in month_df.iterrows()
        ]

        top_skus = (
            df.groupby(["product_key", "product_name", "category_name"], as_index=False)["quantity_sold"]
            .sum()
            .sort_values("quantity_sold", ascending=False)
            .head(8)
        )
        product_comparison = [
            {
                "product_key": r["product_key"],
                "product_name": r["product_name"],
                "category_name": r["category_name"],
                "total_units": int(r["quantity_sold"]),
            }
            for _, r in top_skus.iterrows()
        ]

        return Response(
            {
                "day_of_week": dow_series,
                "monthly": month_series,
                "product_comparison": product_comparison,
            }
        )
