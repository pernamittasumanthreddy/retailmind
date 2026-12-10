"""Authentication, Role, and Login Activity models."""

import secrets
from datetime import timedelta
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Role(models.Model):
    """Normalized role definitions for RetailMind RBAC."""

    SUPER_ADMIN = "super_admin"
    STORE_OWNER = "store_owner"
    INVENTORY_MANAGER = "inventory_manager"
    SALES_ANALYST = "sales_analyst"

    CODE_CHOICES = [
        (SUPER_ADMIN, "Super Admin"),
        (STORE_OWNER, "Store Owner"),
        (INVENTORY_MANAGER, "Inventory Manager"),
        (SALES_ANALYST, "Sales Analyst"),
    ]

    code = models.CharField(max_length=40, unique=True, choices=CODE_CHOICES)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True, default="")
    permissions = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class User(AbstractUser):
    """Custom RetailMind user with role, assigned stores, and account status."""

    STATUS_ACTIVE = "active"
    STATUS_SUSPENDED = "suspended"
    STATUS_PENDING = "pending"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_SUSPENDED, "Suspended"),
        (STATUS_PENDING, "Pending"),
    ]

    email = models.EmailField(unique=True, db_index=True)
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )
    assigned_stores = models.ManyToManyField(
        "stores.Store",
        blank=True,
        related_name="users",
    )
    active_store = models.ForeignKey(
        "stores.Store",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="active_users",
    )
    phone = models.CharField(max_length=32, blank=True, default="")
    job_title = models.CharField(max_length=100, blank=True, default="")
    account_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    @property
    def role_code(self) -> str:
        if self.is_superuser:
            return Role.SUPER_ADMIN
        return self.role.code if self.role else Role.SALES_ANALYST

    @property
    def is_super_admin(self) -> bool:
        return self.is_superuser or self.role_code == Role.SUPER_ADMIN

    def __str__(self) -> str:
        return f"{self.email} ({self.role_code})"


class LoginActivity(models.Model):
    """Audit trail for local login attempts."""

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="login_activities",
    )
    email_attempted = models.EmailField(db_index=True)
    success = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True, default="")
    failure_reason = models.CharField(max_length=255, blank=True, default="")
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name_plural = "Login activities"

    def __str__(self) -> str:
        status = "OK" if self.success else "FAIL"
        return f"[{status}] {self.email_attempted} @ {self.timestamp}"


class PasswordResetToken(models.Model):
    """Local offline-compatible password reset verification token."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_tokens")
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def issue_for_user(cls, user: User, ttl_minutes: int = 30) -> "PasswordResetToken":
        token = secrets.token_urlsafe(24)
        return cls.objects.create(
            user=user,
            token=token,
            expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
        )

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and timezone.now() <= self.expires_at
