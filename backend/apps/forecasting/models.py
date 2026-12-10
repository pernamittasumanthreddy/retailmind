"""Dataset upload, historical sales, ML model versioning, and forecast result models."""

from django.conf import settings
from django.db import models


class UploadedDataset(models.Model):
    """Uploaded CSV dataset with validation summary and import lifecycle."""

    STATUS_UPLOADED = "uploaded"
    STATUS_VALIDATED = "validated"
    STATUS_IMPORTED = "imported"
    STATUS_FAILED = "failed"

    STATUS_CHOICES = [
        (STATUS_UPLOADED, "Uploaded"),
        (STATUS_VALIDATED, "Validated"),
        (STATUS_IMPORTED, "Imported"),
        (STATUS_FAILED, "Failed"),
    ]

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="datasets")
    name = models.CharField(max_length=180)
    file_name = models.CharField(max_length=255)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_VALIDATED)
    is_synthetic = models.BooleanField(default=False, db_index=True)
    total_rows = models.PositiveIntegerField(default=0)
    valid_rows = models.PositiveIntegerField(default=0)
    invalid_rows = models.PositiveIntegerField(default=0)
    duplicate_rows = models.PositiveIntegerField(default=0)
    column_mapping = models.JSONField(default=dict)
    validation_report = models.JSONField(default=dict)
    raw_csv_text = models.TextField(blank=True, default="")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_datasets",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    imported_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]


class HistoricalSale(models.Model):
    """Normalized historical daily sales record for ML model training."""

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="historical_sales")
    dataset = models.ForeignKey(
        UploadedDataset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="records",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="historical_sales",
    )
    external_product_id = models.CharField(max_length=64, db_index=True)
    product_name = models.CharField(max_length=200)
    category_name = models.CharField(max_length=120, db_index=True)
    sale_date = models.DateField(db_index=True)
    quantity_sold = models.PositiveIntegerField()
    unit_selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    unit_purchase_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_promotion = models.BooleanField(default=False)
    is_holiday = models.BooleanField(default=False)
    is_synthetic = models.BooleanField(default=False, db_index=True)
    record_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("store", "record_hash")]
        ordering = ["-sale_date"]
        indexes = [
            models.Index(fields=["store", "sale_date"]),
            models.Index(fields=["store", "external_product_id", "sale_date"]),
        ]


class MLModelVersion(models.Model):
    """Versioned locally trained Scikit-learn / Joblib model metadata."""

    ALGO_CHOICES = [
        ("linear_regression", "Linear Regression"),
        ("random_forest", "Random Forest Regressor"),
        ("gradient_boosting", "Gradient Boosting Regressor"),
        ("hist_gradient_boosting", "HistGradientBoosting Regressor"),
        ("movement_classifier", "Random Forest Movement Classifier"),
    ]

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ml_models",
    )
    model_name = models.CharField(max_length=140)
    algorithm = models.CharField(max_length=40, choices=ALGO_CHOICES, db_index=True)
    version_tag = models.CharField(max_length=48)
    artifact_path = models.CharField(max_length=500)
    feature_columns = models.JSONField(default=list)
    hyperparameters = models.JSONField(default=dict)
    mae = models.FloatField(default=0.0)
    rmse = models.FloatField(default=0.0)
    r2_score = models.FloatField(default=0.0)
    wape = models.FloatField(default=0.0)
    training_rows = models.PositiveIntegerField(default=0)
    test_rows = models.PositiveIntegerField(default=0)
    validation_series = models.JSONField(default=list)
    is_active = models.BooleanField(default=False, db_index=True)
    trained_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="trained_models",
    )
    trained_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-trained_at", "rmse"]


class ForecastResult(models.Model):
    """Persisted demand, revenue, and profit forecast generated by a trained model."""

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="forecasts")
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="forecasts",
    )
    product_key = models.CharField(max_length=64, db_index=True)
    product_name = models.CharField(max_length=200)
    category_name = models.CharField(max_length=120)
    model_version = models.ForeignKey(MLModelVersion, on_delete=models.CASCADE, related_name="forecasts")
    forecast_date = models.DateField(db_index=True)
    horizon_days = models.PositiveIntegerField(default=1)
    predicted_quantity = models.FloatField()
    lower_bound = models.FloatField(default=0.0)
    upper_bound = models.FloatField(default=0.0)
    uncertainty_note = models.CharField(max_length=180, blank=True, default="")
    actual_quantity = models.FloatField(null=True, blank=True)
    predicted_revenue = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    predicted_profit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["forecast_date", "product_key"]
        indexes = [
            models.Index(fields=["store", "model_version", "forecast_date"]),
        ]
