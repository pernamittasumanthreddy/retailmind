"""Supplier, supplier-product mapping, and purchase order models."""

from django.conf import settings
from django.db import models


class Supplier(models.Model):
    """Local supplier profile and lead-time configuration."""

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="suppliers")
    code = models.CharField(max_length=40, db_index=True)
    name = models.CharField(max_length=180)
    contact_person = models.CharField(max_length=120, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=32, blank=True, default="")
    address = models.TextField(blank=True, default="")
    default_lead_time_days = models.PositiveIntegerField(default=5)
    payment_terms = models.CharField(max_length=80, default="Net 30")
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=4.50)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("store", "code")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class SupplierProduct(models.Model):
    """Mapping between a supplier and supplied retail products."""

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="supplier_products")
    product = models.ForeignKey("products.Product", on_delete=models.CASCADE, related_name="supplier_links")
    supplier_sku = models.CharField(max_length=64, blank=True, default="")
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    lead_time_days = models.PositiveIntegerField(default=5)
    minimum_order_qty = models.PositiveIntegerField(default=10)
    is_preferred = models.BooleanField(default=True)

    class Meta:
        unique_together = [("supplier", "product")]

    def __str__(self) -> str:
        return f"{self.supplier.name} -> {self.product.sku}"


class PurchaseOrder(models.Model):
    """Purchase order placed with a local supplier."""

    STATUS_DRAFT = "draft"
    STATUS_ORDERED = "ordered"
    STATUS_PARTIAL = "partially_received"
    STATUS_RECEIVED = "received"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_ORDERED, "Ordered"),
        (STATUS_PARTIAL, "Partially Received"),
        (STATUS_RECEIVED, "Received"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="purchase_orders")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    po_number = models.CharField(max_length=40, unique=True, db_index=True)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_ORDERED, db_index=True)
    order_date = models.DateField()
    expected_delivery_date = models.DateField(null=True, blank=True)
    received_date = models.DateField(null=True, blank=True)
    total_cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_purchase_orders",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-order_date", "-id"]

    def __str__(self) -> str:
        return f"{self.po_number} ({self.supplier.name})"


class PurchaseOrderItem(models.Model):
    """Line item inside a purchase order."""

    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("products.Product", on_delete=models.PROTECT, related_name="purchase_order_items")
    quantity_ordered = models.PositiveIntegerField()
    quantity_received = models.PositiveIntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self) -> str:
        return f"{self.purchase_order.po_number}: {self.product.sku} x {self.quantity_ordered}"
