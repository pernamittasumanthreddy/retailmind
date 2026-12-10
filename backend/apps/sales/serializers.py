"""Sales serializers and atomic checkout creation."""

import uuid
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.inventory.models import InventoryTransaction
from apps.inventory.services import apply_stock_movement
from apps.products.models import Product
from .models import Sale, SaleItem


class SaleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    category_name = serializers.CharField(source="product.category.name", read_only=True)

    class Meta:
        model = SaleItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "category_name",
            "quantity",
            "unit_selling_price",
            "unit_purchase_price",
            "discount_amount",
            "line_subtotal",
            "line_cogs",
            "line_profit",
        ]


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    store_name = serializers.CharField(source="store.name", read_only=True)
    net_revenue = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    gross_margin_percent = serializers.FloatField(read_only=True)
    created_by_email = serializers.CharField(source="created_by.email", read_only=True, default=None)

    class Meta:
        model = Sale
        fields = [
            "id",
            "store",
            "store_name",
            "invoice_number",
            "sold_at",
            "customer_name",
            "customer_email",
            "subtotal",
            "discount_amount",
            "tax_amount",
            "total_amount",
            "net_revenue",
            "total_cogs",
            "gross_profit",
            "gross_margin_percent",
            "payment_status",
            "payment_method",
            "notes",
            "is_synthetic",
            "created_by_email",
            "items",
            "created_at",
        ]


class SaleItemInputSerializer(serializers.Serializer):
    product = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    unit_selling_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    discount_amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, default=Decimal("0.00"))


class SaleCreateSerializer(serializers.Serializer):
    store = serializers.IntegerField(required=False)
    sold_at = serializers.DateTimeField(required=False)
    customer_name = serializers.CharField(max_length=160, required=False, allow_blank=True, default="Walk-in Customer")
    customer_email = serializers.EmailField(required=False, allow_blank=True, default="")
    discount_amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, default=Decimal("0.00"))
    tax_rate_percent = serializers.DecimalField(max_digits=5, decimal_places=2, required=False)
    payment_status = serializers.ChoiceField(choices=Sale.PAYMENT_STATUS_CHOICES, default=Sale.PAYMENT_PAID)
    payment_method = serializers.ChoiceField(choices=Sale.PAYMENT_METHOD_CHOICES, default=Sale.METHOD_CARD)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = SaleItemInputSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("At least one product item is required.")
        return items

    @transaction.atomic
    def create(self, validated_data):
        store = validated_data["resolved_store"]
        user = validated_data["created_by"]
        items_data = validated_data["items"]
        order_discount = Decimal(validated_data.get("discount_amount") or 0)
        if order_discount < 0:
            raise serializers.ValidationError({"discount_amount": "Order discount cannot be negative."})

        tax_rate = validated_data.get("tax_rate_percent")
        if tax_rate is None:
            tax_rate = store.tax_rate_percent

        sold_at = validated_data.get("sold_at") or timezone.now()
        invoice_number = f"INV-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        subtotal = Decimal("0.00")
        item_discounts_total = Decimal("0.00")
        total_cogs = Decimal("0.00")
        prepared_lines = []

        for line in items_data:
            product = Product.objects.select_for_update().filter(pk=line["product"], store=store).first()
            if not product:
                raise serializers.ValidationError({"items": f"Product ID {line['product']} does not belong to this store."})
            qty = line["quantity"]
            unit_sell = Decimal(line.get("unit_selling_price") or product.selling_price)
            unit_cost = product.purchase_price
            line_discount = Decimal(line.get("discount_amount") or 0)
            if line_discount < 0:
                raise serializers.ValidationError({"items": "Item discount cannot be negative."})

            gross_line = (unit_sell * Decimal(qty)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            net_line = max(Decimal("0.00"), gross_line - line_discount)
            line_cogs = (unit_cost * Decimal(qty)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            line_profit = (net_line - line_cogs).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            subtotal += gross_line
            item_discounts_total += line_discount
            total_cogs += line_cogs
            prepared_lines.append({
                "product": product,
                "quantity": qty,
                "unit_selling_price": unit_sell,
                "unit_purchase_price": unit_cost,
                "discount_amount": line_discount,
                "line_subtotal": net_line,
                "line_cogs": line_cogs,
                "line_profit": line_profit,
            })

        total_discount = item_discounts_total + order_discount
        net_revenue = max(Decimal("0.00"), subtotal - total_discount)
        tax_amount = (net_revenue * (Decimal(tax_rate) / Decimal("100.00"))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        total_amount = (net_revenue + tax_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        gross_profit = (net_revenue - total_cogs).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        sale = Sale.objects.create(
            store=store,
            invoice_number=invoice_number,
            sold_at=sold_at,
            customer_name=validated_data.get("customer_name") or "Walk-in Customer",
            customer_email=validated_data.get("customer_email") or "",
            subtotal=subtotal,
            discount_amount=total_discount,
            tax_amount=tax_amount,
            total_amount=total_amount,
            total_cogs=total_cogs,
            gross_profit=gross_profit,
            payment_status=validated_data.get("payment_status", Sale.PAYMENT_PAID),
            payment_method=validated_data.get("payment_method", Sale.METHOD_CARD),
            notes=validated_data.get("notes", ""),
            created_by=user,
        )

        for pl in prepared_lines:
            SaleItem.objects.create(sale=sale, **pl)
            apply_stock_movement(
                product=pl["product"],
                quantity_delta=-pl["quantity"],
                transaction_type=InventoryTransaction.TYPE_SALE,
                user=user,
                unit_cost=pl["unit_purchase_price"],
                reference_type="Sale",
                reference_id=sale.invoice_number,
                note=f"Sold {pl['quantity']} units on {sale.invoice_number}",
            )

        return sale
