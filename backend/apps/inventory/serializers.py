"""Inventory serializers."""

from rest_framework import serializers
from .models import InventoryTransaction, StockReconciliation


class InventoryTransactionSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    created_by_email = serializers.CharField(source="created_by.email", read_only=True, default="System")

    class Meta:
        model = InventoryTransaction
        fields = [
            "id",
            "store",
            "product",
            "product_name",
            "product_sku",
            "transaction_type",
            "quantity_delta",
            "stock_before",
            "stock_after",
            "unit_cost",
            "reference_type",
            "reference_id",
            "note",
            "created_by_email",
            "created_at",
        ]


class StockMovementInputSerializer(serializers.Serializer):
    product = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class StockAdjustmentInputSerializer(serializers.Serializer):
    product = serializers.IntegerField()
    quantity_delta = serializers.IntegerField()
    reason = serializers.CharField(required=False, allow_blank=True, default="Manual stock adjustment")


class StockReconciliationSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    reconciled_by_email = serializers.CharField(source="reconciled_by.email", read_only=True, default=None)

    class Meta:
        model = StockReconciliation
        fields = [
            "id",
            "store",
            "product",
            "product_name",
            "product_sku",
            "system_quantity",
            "counted_quantity",
            "variance",
            "reason",
            "reconciled_by_email",
            "reconciled_at",
        ]
