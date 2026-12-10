"""Product and Category API views including CSV import/export, bulk updates, and history."""

import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation
from django.db.models import Count, F
from django.http import HttpResponse
from django.utils.text import slugify
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response

from apps.accounts.permissions import RolePermission, StoreScopedMixin
from apps.audit.services import record_audit_log
from apps.inventory.models import InventoryTransaction
from apps.stores.services import resolve_store_for_request
from .models import Category, Product, ProductHistory
from .serializers import CategorySerializer, ProductHistorySerializer, ProductSerializer

TRACKED_FIELDS = ["name", "purchase_price", "selling_price", "current_stock", "minimum_stock", "maximum_stock", "is_active"]


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner", "inventory_manager"]
    search_fields = ["name", "description"]

    def get_queryset(self):
        return Category.objects.annotate(product_count=Count("products", distinct=True)).order_by("name")

    def perform_create(self, serializer):
        name = serializer.validated_data["name"]
        slug = serializer.validated_data.get("slug") or slugify(name)
        cat = serializer.save(slug=slug)
        record_audit_log(
            actor=self.request.user,
            action="CATEGORY_CREATED",
            resource_type="Category",
            resource_id=cat.id,
            summary=f"Created category {cat.name}",
            request=self.request,
        )


class ProductViewSet(StoreScopedMixin, viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner", "inventory_manager"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    search_fields = ["sku", "name", "brand", "description", "category__name"]
    filterset_fields = ["category", "supplier", "is_active", "is_synthetic", "store"]
    ordering_fields = ["name", "sku", "selling_price", "purchase_price", "current_stock", "created_at", "expiry_date"]

    def get_queryset(self):
        base = Product.objects.select_related("store", "category", "supplier")
        qs = self.get_store_queryset(base)
        stock_status = self.request.query_params.get("stock_status")
        if stock_status == "out_of_stock":
            qs = qs.filter(current_stock__lte=0)
        elif stock_status == "low_stock":
            qs = qs.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock"))
        elif stock_status == "overstock":
            qs = qs.filter(current_stock__gt=F("maximum_stock"))
        elif stock_status == "healthy":
            qs = qs.filter(current_stock__gt=F("minimum_stock"), current_stock__lte=F("maximum_stock"))
        return qs.order_by("name")

    def perform_create(self, serializer):
        store = serializer.validated_data.get("store") or resolve_store_for_request(self.request)
        product = serializer.save(store=store)
        if product.current_stock > 0:
            InventoryTransaction.objects.create(
                store=store,
                product=product,
                transaction_type="stock_in",
                quantity_delta=product.current_stock,
                stock_before=0,
                stock_after=product.current_stock,
                unit_cost=product.purchase_price,
                reference_type="Product",
                reference_id=str(product.id),
                note="Initial opening stock on product creation",
                created_by=self.request.user,
            )
        ProductHistory.objects.create(
            product=product,
            changed_by=self.request.user,
            field_name="created",
            old_value="",
            new_value=f"SKU={product.sku}, Stock={product.current_stock}",
            note="Product created",
        )
        record_audit_log(
            actor=self.request.user,
            store=store,
            action="PRODUCT_CREATED",
            resource_type="Product",
            resource_id=product.id,
            summary=f"Created product {product.sku} ({product.name})",
            request=self.request,
        )

    def perform_update(self, serializer):
        existing = self.get_object()
        old_snapshot = {field: str(getattr(existing, field)) for field in TRACKED_FIELDS}
        product = serializer.save()
        for field in TRACKED_FIELDS:
            new_val = str(getattr(product, field))
            if new_val != old_snapshot[field]:
                ProductHistory.objects.create(
                    product=product,
                    changed_by=self.request.user,
                    field_name=field,
                    old_value=old_snapshot[field],
                    new_value=new_val,
                    note="Updated via product catalog",
                )
        record_audit_log(
            actor=self.request.user,
            store=product.store,
            action="PRODUCT_UPDATED",
            resource_type="Product",
            resource_id=product.id,
            summary=f"Updated product {product.sku} ({product.name})",
            request=self.request,
        )

    def perform_destroy(self, instance):
        record_audit_log(
            actor=self.request.user,
            store=instance.store,
            action="PRODUCT_DELETED",
            resource_type="Product",
            resource_id=instance.id,
            summary=f"Deleted product {instance.sku} ({instance.name})",
            request=self.request,
        )
        instance.delete()

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        product = self.get_object()
        entries = product.history.select_related("changed_by").all()
        return Response(ProductHistorySerializer(entries, many=True).data)

    @action(detail=False, methods=["post"], url_path="bulk-update")
    def bulk_update(self, request):
        """Update prices, minimum/maximum stock, or active status across selected product IDs."""
        product_ids = request.data.get("product_ids", [])
        updates = request.data.get("updates", {})
        if not product_ids or not updates:
            return Response(
                {"detail": "Both product_ids and updates are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        allowed_fields = {"purchase_price", "selling_price", "minimum_stock", "maximum_stock", "is_active"}
        clean_updates = {k: v for k, v in updates.items() if k in allowed_fields}
        if not clean_updates:
            return Response({"detail": "No valid update fields supplied."}, status=status.HTTP_400_BAD_REQUEST)

        products = list(self.get_queryset().filter(id__in=product_ids))
        updated_count = 0
        for product in products:
            for field, value in clean_updates.items():
                old_val = str(getattr(product, field))
                setattr(product, field, value)
                ProductHistory.objects.create(
                    product=product,
                    changed_by=request.user,
                    field_name=field,
                    old_value=old_val,
                    new_value=str(value),
                    note="Bulk product update",
                )
            product.save()
            updated_count += 1

        return Response({"updated_count": updated_count})

    @action(detail=False, methods=["get"], url_path="export-csv")
    def export_csv(self, request):
        qs = self.filter_queryset(self.get_queryset())
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="retailmind_products.csv"'
        writer = csv.writer(response)
        writer.writerow([
            "sku",
            "name",
            "category",
            "brand",
            "purchase_price",
            "selling_price",
            "current_stock",
            "minimum_stock",
            "maximum_stock",
            "expiry_date",
            "is_active",
        ])
        for p in qs:
            writer.writerow([
                p.sku,
                p.name,
                p.category.name,
                p.brand,
                p.purchase_price,
                p.selling_price,
                p.current_stock,
                p.minimum_stock,
                p.maximum_stock,
                p.expiry_date.isoformat() if p.expiry_date else "",
                p.is_active,
            ])
        return response

    @action(detail=False, methods=["post"], url_path="import-csv")
    def import_csv(self, request):
        csv_file = request.FILES.get("file")
        if not csv_file:
            return Response({"detail": "CSV file is required under field 'file'."}, status=status.HTTP_400_BAD_REQUEST)
        store = resolve_store_for_request(request)
        decoded = csv_file.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(decoded))

        created_count = 0
        updated_count = 0
        errors = []
        for idx, row in enumerate(reader, start=2):
            sku = (row.get("sku") or "").strip()
            name = (row.get("name") or "").strip()
            cat_name = (row.get("category") or "General").strip()
            if not sku or not name:
                errors.append({"row": idx, "error": "Missing required sku or name"})
                continue
            try:
                purchase_price = Decimal(str(row.get("purchase_price") or "0"))
                selling_price = Decimal(str(row.get("selling_price") or "0"))
                current_stock = int(float(row.get("current_stock") or 0))
                minimum_stock = int(float(row.get("minimum_stock") or 10))
                maximum_stock = int(float(row.get("maximum_stock") or 200))
            except (InvalidOperation, ValueError) as exc:
                errors.append({"row": idx, "sku": sku, "error": f"Invalid numeric value: {exc}"})
                continue

            expiry_raw = (row.get("expiry_date") or "").strip()
            expiry_date = None
            if expiry_raw:
                try:
                    expiry_date = datetime.strptime(expiry_raw, "%Y-%m-%d").date()
                except ValueError:
                    errors.append({"row": idx, "sku": sku, "error": "Invalid expiry_date format (use YYYY-MM-DD)"})
                    continue

            category, _ = Category.objects.get_or_create(
                name=cat_name,
                defaults={"slug": slugify(cat_name) or "general"},
            )
            _, created = Product.objects.update_or_create(
                store=store,
                sku=sku,
                defaults={
                    "name": name,
                    "category": category,
                    "brand": (row.get("brand") or "").strip(),
                    "purchase_price": purchase_price,
                    "selling_price": selling_price,
                    "current_stock": max(0, current_stock),
                    "minimum_stock": max(0, minimum_stock),
                    "maximum_stock": max(minimum_stock, maximum_stock),
                    "expiry_date": expiry_date,
                    "is_active": True,
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        record_audit_log(
            actor=request.user,
            store=store,
            action="PRODUCTS_CSV_IMPORTED",
            resource_type="Product",
            summary=f"Imported products CSV: {created_count} created, {updated_count} updated, {len(errors)} errors",
            request=request,
        )
        return Response(
            {
                "created_count": created_count,
                "updated_count": updated_count,
                "error_count": len(errors),
                "errors": errors[:50],
            }
        )
