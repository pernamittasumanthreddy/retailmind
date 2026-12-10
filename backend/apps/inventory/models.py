"""Permanent inventory transaction ledger and stock reconciliation models."""

from django.conf import settings
from django.db import models


class InventoryTransaction(models.Model):
    """Immutable ledger entry for every stock movement."""

    TYPE_STOCK_IN = "stock_in"
    TYPE_STOCK_OUT = "stock_out"
    TYPE_SALE = "sale"
    TYPE_ADJUSTMENT = "adjustment"
    TYPE_PURCHASE_RECEIPT = "purchase_receipt"
    TYPE_RETURN = "return"
    TYPE_EXPIRED_WRITEOFF = "expired_writeoff"

    TYPE_CHOICES = [
        (TYPE_STOCK_IN, "Stock In"),
        (TYPE_STOCK_OUT, "Stock Out"),
        (TYPE_SALE, "Sale"),
        (TYPE_ADJUSTMENT, "Adjustment"),
        (TYPE_PURCHASE_RECEIPT, "Purchase Receipt"),
        (TYPE_RETURN, "Customer Return"),
        (TYPE_EXPIRED_WRITEOFF, "Expired Write-Off"),
    ]

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="inventory_transactions")
    product = models.ForeignKey("products.Product", on_delete=models.CASCADE, related_name="inventory_transactions")
    transaction_type = models.CharField(max_length=30, choices=TYPE_CHOICES, db_index=True)
    quantity_delta = models.IntegerField()
    stock_before = models.IntegerField()
    stock_after = models.IntegerField()
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reference_type = models.CharField(max_length=60, blank=True, default="")
    reference_id = models.CharField(max_length=64, blank=True, default="")
    note = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_transactions",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["store", "created_at"]),
            models.Index(fields=["product", "created_at"]),
        ]


class StockReconciliation(models.Model):
    """Physical inventory count reconciliation record."""

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="reconciliations")
    product = models.ForeignKey("products.Product", on_delete=models.CASCADE, related_name="reconciliations")
    system_quantity = models.IntegerField()
    counted_quantity = models.IntegerField()
    variance = models.IntegerField()
    reason = models.CharField(max_length=255, blank=True, default="")
    reconciled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reconciliations",
    )
    reconciled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-reconciled_at"]
