"""Internal database-driven alert and notification models."""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Database-driven alert generated from store inventory, sales, and ML signals."""

    ALERT_LOW_INVENTORY = "low_inventory"
    ALERT_OUT_OF_STOCK = "out_of_stock"
    ALERT_OVERSTOCK = "overstock"
    ALERT_DEMAND_SPIKE = "demand_spike"
    ALERT_DECLINING_SALES = "declining_sales"
    ALERT_LOW_MARGIN = "low_margin"
    ALERT_UPCOMING_EXPIRY = "upcoming_expiry"

    ALERT_CHOICES = [
        (ALERT_LOW_INVENTORY, "Low Inventory"),
        (ALERT_OUT_OF_STOCK, "Out of Stock"),
        (ALERT_OVERSTOCK, "Overstock"),
        (ALERT_DEMAND_SPIKE, "Unexpected Demand Change"),
        (ALERT_DECLINING_SALES, "Declining Sales"),
        (ALERT_LOW_MARGIN, "Low Profit Margin"),
        (ALERT_UPCOMING_EXPIRY, "Upcoming Product Expiry"),
    ]

    SEVERITY_INFO = "info"
    SEVERITY_WARNING = "warning"
    SEVERITY_CRITICAL = "critical"

    SEVERITY_CHOICES = [
        (SEVERITY_INFO, "Info"),
        (SEVERITY_WARNING, "Warning"),
        (SEVERITY_CRITICAL, "Critical"),
    ]

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="notifications")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    alert_type = models.CharField(max_length=40, choices=ALERT_CHOICES, db_index=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default=SEVERITY_WARNING)
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_product = models.ForeignKey(
        "products.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications",
    )
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["store", "is_read", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.severity}] {self.title}"
