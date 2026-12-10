"""Store and system configuration models."""

from django.conf import settings
from django.db import models


class Store(models.Model):
    """Physical or operational retail store location."""

    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=160)
    address = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    state = models.CharField(max_length=100, blank=True, default="")
    country = models.CharField(max_length=100, default="United States")
    phone = models.CharField(max_length=32, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    currency_code = models.CharField(max_length=8, default="USD")
    currency_symbol = models.CharField(max_length=4, default="$")
    tax_rate_percent = models.DecimalField(max_digits=5, decimal_places=2, default=8.25)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class SystemSetting(models.Model):
    """Application-level configuration managed locally by administrators."""

    key = models.CharField(max_length=120, unique=True, db_index=True)
    value = models.JSONField(default=dict)
    description = models.TextField(blank=True, default="")
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_settings",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["key"]

    def __str__(self) -> str:
        return self.key
