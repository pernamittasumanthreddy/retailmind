"""InventoryRecommendation model."""

from django.db import models


class InventoryRecommendation(models.Model):
    """Explainable reorder and stock optimization recommendation per product."""

    STATUS_REORDER_NOW = "reorder_now"
    STATUS_MAINTAIN = "maintain"
    STATUS_REDUCE_PURCHASING = "reduce_purchasing"
    STATUS_EXCESS = "excess_inventory"
    STATUS_STOCKOUT = "stockout_warning"
    STATUS_SLOW_MOVING = "slow_moving"

    STATUS_CHOICES = [
        (STATUS_REORDER_NOW, "Reorder Now"),
        (STATUS_MAINTAIN, "Maintain Current Stock"),
        (STATUS_REDUCE_PURCHASING, "Reduce Future Purchasing"),
        (STATUS_EXCESS, "Excess Inventory Warning"),
        (STATUS_STOCKOUT, "Potential Stockout Warning"),
        (STATUS_SLOW_MOVING, "Slow-Moving Inventory Warning"),
    ]

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="recommendations")
    product = models.ForeignKey("products.Product", on_delete=models.CASCADE, related_name="recommendations")
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, db_index=True)
    current_stock = models.IntegerField()
    pending_purchase_qty = models.PositiveIntegerField(default=0)
    avg_daily_sales = models.FloatField(default=0.0)
    forecasted_lead_time_demand = models.FloatField(default=0.0)
    safety_stock = models.FloatField(default=0.0)
    reorder_point = models.FloatField(default=0.0)
    target_stock = models.FloatField(default=0.0)
    suggested_reorder_qty = models.PositiveIntegerField(default=0)
    lead_time_days = models.PositiveIntegerField(default=5)
    explanation = models.TextField()
    movement_class = models.CharField(max_length=32, default="moderate_moving")
    profitability_class = models.CharField(max_length=32, default="high_profit")
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-suggested_reorder_qty", "current_stock"]
