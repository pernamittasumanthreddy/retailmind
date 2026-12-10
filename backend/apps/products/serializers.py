"""Product and category serializers."""

from rest_framework import serializers
from .models import Category, Product, ProductHistory


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "target_margin_percent",
            "parent",
            "product_count",
            "created_at",
        ]
        read_only_fields = ["created_at"]


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True, default=None)
    store_name = serializers.CharField(source="store.name", read_only=True)
    unit_gross_profit = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    gross_margin_percent = serializers.FloatField(read_only=True)
    stock_status = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "store",
            "store_name",
            "sku",
            "name",
            "description",
            "category",
            "category_name",
            "brand",
            "purchase_price",
            "selling_price",
            "current_stock",
            "minimum_stock",
            "maximum_stock",
            "supplier",
            "supplier_name",
            "image",
            "image_url",
            "expiry_date",
            "is_active",
            "is_synthetic",
            "unit_gross_profit",
            "gross_margin_percent",
            "stock_status",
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
        sku = attrs.get("sku", getattr(self.instance, "sku", None))
        if store and sku:
            qs = Product.objects.filter(store=store, sku=sku)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"sku": "A product with this SKU already exists in this store."})
        purchase = attrs.get("purchase_price", getattr(self.instance, "purchase_price", None))
        selling = attrs.get("selling_price", getattr(self.instance, "selling_price", None))
        min_stock = attrs.get("minimum_stock", getattr(self.instance, "minimum_stock", 0))
        max_stock = attrs.get("maximum_stock", getattr(self.instance, "maximum_stock", 0))
        current_stock = attrs.get("current_stock", getattr(self.instance, "current_stock", 0))

        if purchase is not None and purchase < 0:
            raise serializers.ValidationError({"purchase_price": "Purchase price cannot be negative."})
        if selling is not None and selling < 0:
            raise serializers.ValidationError({"selling_price": "Selling price cannot be negative."})
        if current_stock is not None and current_stock < 0:
            raise serializers.ValidationError({"current_stock": "Stock cannot be negative."})
        if max_stock and min_stock and max_stock < min_stock:
            raise serializers.ValidationError({"maximum_stock": "Maximum stock must be >= minimum stock."})
        return attrs


class ProductHistorySerializer(serializers.ModelSerializer):
    changed_by_email = serializers.CharField(source="changed_by.email", read_only=True, default="System")

    class Meta:
        model = ProductHistory
        fields = ["id", "product", "changed_by_email", "field_name", "old_value", "new_value", "note", "changed_at"]
