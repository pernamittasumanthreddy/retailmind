"""Sale and SaleItem transactional models."""

from django.conf import settings
from django.db import models


class Sale(models.Model):
    """Completed or pending retail order with calculated revenue, COGS, and gross profit."""

    PAYMENT_PAID = "paid"
    PAYMENT_PENDING = "pending"
    PAYMENT_PARTIAL = "partial"
    PAYMENT_REFUNDED = "refunded"

    PAYMENT_STATUS_CHOICES = [
        (PAYMENT_PAID, "Paid"),
        (PAYMENT_PENDING, "Pending"),
        (PAYMENT_PARTIAL, "Partial"),
        (PAYMENT_REFUNDED, "Refunded"),
    ]

    METHOD_CASH = "cash"
    METHOD_CARD = "card"
    METHOD_UPI = "upi"
    METHOD_BANK = "bank_transfer"

    PAYMENT_METHOD_CHOICES = [
        (METHOD_CASH, "Cash"),
        (METHOD_CARD, "Card"),
        (METHOD_UPI, "Digital / UPI"),
        (METHOD_BANK, "Bank Transfer"),
    ]

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="sales")
    invoice_number = models.CharField(max_length=48, unique=True, db_index=True)
    sold_at = models.DateTimeField(db_index=True)
    customer_name = models.CharField(max_length=160, blank=True, default="Walk-in Customer")
    customer_email = models.EmailField(blank=True, default="")
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    total_cogs = models.DecimalField(max_digits=14, decimal_places=2)
    gross_profit = models.DecimalField(max_digits=14, decimal_places=2)
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=PAYMENT_PAID,
        db_index=True,
    )
    payment_method = models.CharField(max_length=24, choices=PAYMENT_METHOD_CHOICES, default=METHOD_CARD)
    notes = models.TextField(blank=True, default="")
    is_synthetic = models.BooleanField(default=False, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_sales",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-sold_at", "-id"]
        indexes = [
            models.Index(fields=["store", "sold_at"]),
            models.Index(fields=["store", "payment_status"]),
        ]

    @property
    def net_revenue(self):
        return self.subtotal - self.discount_amount

    @property
    def gross_margin_percent(self) -> float:
        net = float(self.net_revenue)
        if net <= 0:
            return 0.0
        return round((float(self.gross_profit) / net) * 100, 2)

    def __str__(self) -> str:
        return f"{self.invoice_number} (${self.total_amount})"


class SaleItem(models.Model):
    """Line item belonging to a retail sale order."""

    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("products.Product", on_delete=models.PROTECT, related_name="sale_items")
    quantity = models.PositiveIntegerField()
    unit_selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    unit_purchase_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    line_subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    line_cogs = models.DecimalField(max_digits=14, decimal_places=2)
    line_profit = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        indexes = [
            models.Index(fields=["product", "sale"]),
        ]

    def __str__(self) -> str:
        return f"{self.sale.invoice_number} - {self.product.sku} x {self.quantity}"
