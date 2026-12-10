"""Supplier and purchase order serializers."""

from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from .models import PurchaseOrder, PurchaseOrderItem, Supplier, SupplierProduct


class SupplierSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source="store.name", read_only=True)
    product_count = serializers.IntegerField(read_only=True, default=0)
    po_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Supplier
        fields = [
            "id",
            "store",
            "store_name",
            "code",
            "name",
            "contact_person",
            "email",
            "phone",
            "address",
            "default_lead_time_days",
            "payment_terms",
            "rating",
            "is_active",
            "product_count",
            "po_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]
        extra_kwargs = {"store": {"required": False}}
        validators = []

    def validate(self, attrs):
        request = self.context.get("request")
        store = attrs.get("store") or getattr(self.instance, "store", None)
        if not store and request and getattr(request, "user", None) and request.user.is_authenticated:
            from apps.stores.services import resolve_store_for_request
            store = resolve_store_for_request(request, required=False)
        code = attrs.get("code", getattr(self.instance, "code", None))
        if store and code:
            qs = Supplier.objects.filter(store=store, code=code)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"code": "A supplier with this code already exists in this store."})
        return attrs


class SupplierProductSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)

    class Meta:
        model = SupplierProduct
        fields = [
            "id",
            "supplier",
            "supplier_name",
            "product",
            "product_name",
            "product_sku",
            "supplier_sku",
            "unit_cost",
            "lead_time_days",
            "minimum_order_qty",
            "is_preferred",
        ]


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)

    class Meta:
        model = PurchaseOrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "quantity_ordered",
            "quantity_received",
            "unit_cost",
            "line_total",
        ]
        read_only_fields = ["line_total", "quantity_received"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    items = PurchaseOrderItemSerializer(many=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "store",
            "supplier",
            "supplier_name",
            "po_number",
            "status",
            "order_date",
            "expected_delivery_date",
            "received_date",
            "total_cost",
            "notes",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["po_number", "total_cost", "received_date", "created_at", "updated_at"]
        extra_kwargs = {"store": {"required": False}}

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        if not items_data:
            raise serializers.ValidationError({"items": "Purchase order must include at least one item."})

        if not validated_data.get("po_number"):
            stamp = timezone.now().strftime("%Y%m%d%H%M%S")
            count = PurchaseOrder.objects.count() + 1
            validated_data["po_number"] = f"PO-{stamp}-{count:04d}"

        total_cost = Decimal("0.00")
        po = PurchaseOrder.objects.create(**validated_data)
        for item in items_data:
            qty = item["quantity_ordered"]
            cost = item["unit_cost"]
            line_total = Decimal(qty) * cost
            total_cost += line_total
            PurchaseOrderItem.objects.create(
                purchase_order=po,
                product=item["product"],
                quantity_ordered=qty,
                unit_cost=cost,
                line_total=line_total,
            )
        po.total_cost = total_cost
        po.save(update_fields=["total_cost"])
        return po
