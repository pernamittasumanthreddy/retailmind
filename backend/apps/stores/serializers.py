"""Store and system settings serializers."""

from rest_framework import serializers
from .models import Store, SystemSetting


class StoreSerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Store
        fields = [
            "id",
            "code",
            "name",
            "address",
            "city",
            "state",
            "country",
            "phone",
            "email",
            "currency_code",
            "currency_symbol",
            "tax_rate_percent",
            "is_active",
            "product_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class SystemSettingSerializer(serializers.ModelSerializer):
    updated_by_email = serializers.CharField(source="updated_by.email", read_only=True, default=None)

    class Meta:
        model = SystemSetting
        fields = ["id", "key", "value", "description", "updated_by", "updated_by_email", "updated_at"]
        read_only_fields = ["updated_by", "updated_at"]
