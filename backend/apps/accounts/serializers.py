"""Accounts serializers for authentication, registration, RBAC, and profiles."""

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.utils.text import slugify
from rest_framework import serializers
from apps.stores.models import Store
from apps.stores.serializers import StoreSerializer
from .models import LoginActivity, Role, User


def ensure_default_roles() -> dict[str, Role]:
    """Ensure the four core RetailMind roles exist in the database."""
    defaults = [
        (
            Role.SUPER_ADMIN,
            "Super Admin",
            "Full system administration across all stores, users, ML models, and settings.",
            ["*"],
        ),
        (
            Role.STORE_OWNER,
            "Store Owner",
            "Full operational control over assigned retail stores, staff, finances, and forecasts.",
            ["store:*", "products:*", "sales:*", "inventory:*", "forecasting:*", "reports:*"],
        ),
        (
            Role.INVENTORY_MANAGER,
            "Inventory Manager",
            "Manages catalog, stock movements, suppliers, purchase orders, and reorder planning.",
            ["products:*", "inventory:*", "suppliers:*", "recommendations:read", "reports:read"],
        ),
        (
            Role.SALES_ANALYST,
            "Sales Analyst",
            "Analyzes sales, profit intelligence, demand forecasts, datasets, and scenario modeling.",
            ["sales:*", "forecasting:*", "profit:read", "reports:*", "products:read"],
        ),
    ]
    roles = {}
    for code, name, desc, perms in defaults:
        role, _ = Role.objects.get_or_create(
            code=code,
            defaults={"name": name, "description": desc, "permissions": perms},
        )
        roles[code] = role
    return roles


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "code", "name", "description", "permissions"]


class UserSerializer(serializers.ModelSerializer):
    role_code = serializers.CharField(read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True, default="Sales Analyst")
    assigned_stores_detail = StoreSerializer(source="assigned_stores", many=True, read_only=True)
    active_store_detail = StoreSerializer(source="active_store", read_only=True)
    role_id = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(), source="role", write_only=True, required=False
    )
    store_ids = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.all(), source="assigned_stores", many=True, write_only=True, required=False
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "job_title",
            "account_status",
            "role",
            "role_id",
            "role_code",
            "role_name",
            "assigned_stores",
            "store_ids",
            "assigned_stores_detail",
            "active_store",
            "active_store_detail",
            "last_login",
            "created_at",
        ]
        read_only_fields = ["id", "last_login", "created_at", "role", "assigned_stores"]


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    username = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    job_title = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    role_code = serializers.ChoiceField(
        choices=[Role.STORE_OWNER, Role.INVENTORY_MANAGER, Role.SALES_ANALYST],
        default=Role.STORE_OWNER,
        required=False,
    )
    store_name = serializers.CharField(max_length=160, required=False, allow_blank=True)

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        roles = ensure_default_roles()
        email = validated_data["email"]
        base_username = validated_data.get("username") or slugify(email.split("@")[0]) or "user"
        username = base_username
        counter = 1
        while User.objects.filter(username=username).exists():
            counter += 1
            username = f"{base_username}-{counter}"

        role_code = validated_data.get("role_code", Role.STORE_OWNER)
        role = roles.get(role_code, roles[Role.STORE_OWNER])

        user = User.objects.create_user(
            username=username,
            email=email,
            password=validated_data["password"],
            first_name=validated_data["first_name"],
            last_name=validated_data.get("last_name", ""),
            phone=validated_data.get("phone", ""),
            job_title=validated_data.get("job_title", ""),
            role=role,
            account_status=User.STATUS_ACTIVE,
        )

        store_name = (validated_data.get("store_name") or "").strip()
        if store_name:
            code_base = slugify(store_name).upper().replace("-", "")[:12] or "STORE"
            code = code_base
            idx = 1
            while Store.objects.filter(code=code).exists():
                idx += 1
                code = f"{code_base[:9]}{idx}"
            store = Store.objects.create(code=code, name=store_name, email=email)
            user.assigned_stores.add(store)
            user.active_store = store
            user.save(update_fields=["active_store"])
        else:
            existing_store = Store.objects.filter(is_active=True).first()
            if existing_store:
                user.assigned_stores.add(existing_store)
                user.active_store = existing_store
                user.save(update_fields=["active_store"])

        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        password = attrs["password"]
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            raise serializers.ValidationError({"detail": "Invalid email or password."})
        if user.account_status != User.STATUS_ACTIVE:
            raise serializers.ValidationError(
                {"detail": f"Account is currently {user.account_status}. Contact an administrator."}
            )
        authenticated = authenticate(username=user.email, password=password)
        if not authenticated:
            raise serializers.ValidationError({"detail": "Invalid email or password."})
        attrs["user"] = authenticated
        return attrs


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone", "job_title", "active_store"]

    def validate_active_store(self, value):
        user = self.instance
        if value is None:
            return None
        if user.is_super_admin:
            return value
        if not user.assigned_stores.filter(pk=value.pk).exists():
            raise serializers.ValidationError("You are not assigned to this store.")
        return value


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class LoginActivitySerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True, default=None)

    class Meta:
        model = LoginActivity
        fields = [
            "id",
            "user",
            "user_email",
            "email_attempted",
            "success",
            "ip_address",
            "user_agent",
            "failure_reason",
            "timestamp",
        ]
