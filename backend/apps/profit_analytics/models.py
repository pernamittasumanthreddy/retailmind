"""ProfitAnalysis model."""

from django.db import models


class ProfitAnalysis(models.Model):
    """Persisted profit summary snapshot per store, product, or category."""

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="profit_analyses")
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="profit_analyses",
    )
    category = models.ForeignKey(
        "products.Category",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="profit_analyses",
    )
    period_start = models.DateField()
    period_end = models.DateField()
    revenue = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    cogs = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    gross_profit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    gross_margin_percent = models.FloatField(default=0.0)
    units_sold = models.PositiveIntegerField(default=0)
    classification_tag = models.CharField(max_length=60, blank=True, default="")
    computed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-computed_at", "-gross_profit"]
        verbose_name_plural = "Profit analyses"
