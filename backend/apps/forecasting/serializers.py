"""Forecasting and dataset serializers."""

from rest_framework import serializers
from .models import ForecastResult, HistoricalSale, MLModelVersion, UploadedDataset


class UploadedDatasetSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.CharField(source="uploaded_by.email", read_only=True, default=None)

    class Meta:
        model = UploadedDataset
        fields = [
            "id",
            "store",
            "name",
            "file_name",
            "status",
            "is_synthetic",
            "total_rows",
            "valid_rows",
            "invalid_rows",
            "duplicate_rows",
            "column_mapping",
            "validation_report",
            "uploaded_by_email",
            "uploaded_at",
            "imported_at",
        ]


class HistoricalSaleSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistoricalSale
        fields = [
            "id",
            "store",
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
            "is_synthetic",
        ]


class MLModelVersionSerializer(serializers.ModelSerializer):
    trained_by_email = serializers.CharField(source="trained_by.email", read_only=True, default=None)

    class Meta:
        model = MLModelVersion
        fields = [
            "id",
            "store",
            "model_name",
            "algorithm",
            "version_tag",
            "feature_columns",
            "hyperparameters",
            "mae",
            "rmse",
            "r2_score",
            "wape",
            "training_rows",
            "test_rows",
            "validation_series",
            "is_active",
            "trained_by_email",
            "trained_at",
        ]


class ForecastResultSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model_version.model_name", read_only=True)
    algorithm = serializers.CharField(source="model_version.algorithm", read_only=True)

    class Meta:
        model = ForecastResult
        fields = [
            "id",
            "store",
            "product",
            "product_key",
            "product_name",
            "category_name",
            "model_version",
            "model_name",
            "algorithm",
            "forecast_date",
            "horizon_days",
            "predicted_quantity",
            "lower_bound",
            "upper_bound",
            "uncertainty_note",
            "actual_quantity",
            "predicted_revenue",
            "predicted_profit",
            "generated_at",
        ]
