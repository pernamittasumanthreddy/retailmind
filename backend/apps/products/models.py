"""Category, Product, and ProductHistory models."""

from decimal import Decimal
from django.conf import settings
from django.db import models


class Category(models.Model):
    """Product category with target profit margin benchmark."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True, default="")
    target_margin_percent = models.DecimalField(max_digits=5, decimal_places=2, default=28.00)
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subcategories",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Retail SKU item belonging to a specific store."""

    store = models.ForeignKey("stores.Store", on_delete=models.CASCADE, related_name="products")
    sku = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    description = models.TextField(blank=True, default="")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    brand = models.CharField(max_length=120, blank=True, default="")
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    current_stock = models.IntegerField(default=0)
    minimum_stock = models.PositiveIntegerField(default=10)
    maximum_stock = models.PositiveIntegerField(default=200)
    supplier = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    image = models.ImageField(upload_to="products/", null=True, blank=True)
    image_url = models.CharField(max_length=500, blank=True, default="")
    expiry_date = models.DateField(null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_synthetic = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("store", "sku")]
        ordering = ["name"]
        indexes = [
            models.Index(fields=["store", "category"]),
            models.Index(fields=["store", "current_stock"]),
        ]

    @property
    def unit_gross_profit(self) -> Decimal:
        return self.selling_price - self.purchase_price

    @property
    def gross_margin_percent(self) -> float:
        if self.selling_price <= 0:
            return 0.0
        return round(float((self.selling_price - self.purchase_price) / self.selling_price * 100), 2)

    @property
    def stock_status(self) -> str:
        if self.current_stock <= 0:
            return "out_of_stock"
        if self.current_stock <= self.minimum_stock:
            return "low_stock"
        if self.current_stock > self.maximum_stock:
            return "overstock"
        return "healthy"

    def __str__(self) -> str:
        return f"{self.sku} - {self.name}"


class ProductHistory(models.Model):
    """Audit trail of field-level changes on a product."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="history")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="product_changes",
    )
    field_name = models.CharField(max_length=80)
    old_value = models.TextField(blank=True, default="")
    new_value = models.TextField(blank=True, default="")
    note = models.CharField(max_length=255, blank=True, default="")
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]
        verbose_name_plural = "Product histories"
