"""Inventory management views: movements, alerts, valuation, expiration, turnover, reconciliation."""

from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission, StoreScopedMixin
from apps.audit.services import record_audit_log
from apps.products.models import Product
from apps.sales.models import SaleItem
from apps.stores.services import resolve_store_for_request
from .models import InventoryTransaction, StockReconciliation
from .serializers import (
    InventoryTransactionSerializer,
    StockAdjustmentInputSerializer,
    StockMovementInputSerializer,
    StockReconciliationSerializer,
)
from .services import apply_stock_movement


class InventoryTransactionViewSet(StoreScopedMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = InventoryTransactionSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    filterset_fields = ["transaction_type", "product", "store"]
    search_fields = ["product__name", "product__sku", "note", "reference_id"]

    def get_queryset(self):
        base = InventoryTransaction.objects.select_related("product", "created_by", "store")
        return self.get_store_queryset(base)


class StockInView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager"]

    def post(self, request):
        serializer = StockMovementInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        store = resolve_store_for_request(request)
        product = Product.objects.filter(pk=serializer.validated_data["product"], store=store).first()
        if not product:
            return Response({"detail": "Product not found in active store."}, status=status.HTTP_404_NOT_FOUND)

        tx = apply_stock_movement(
            product=product,
            quantity_delta=serializer.validated_data["quantity"],
            transaction_type=InventoryTransaction.TYPE_STOCK_IN,
            user=request.user,
            unit_cost=serializer.validated_data.get("unit_cost"),
            reference_type="ManualStockIn",
            note=serializer.validated_data["note"] or "Stock-in entry",
        )
        record_audit_log(
            actor=request.user,
            store=store,
            action="INVENTORY_STOCK_IN",
            resource_type="Product",
            resource_id=product.id,
            summary=f"Stock-in +{tx.quantity_delta} for {product.sku} (new stock: {tx.stock_after})",
            request=request,
        )
        return Response(InventoryTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)


class StockOutView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager"]

    def post(self, request):
        serializer = StockMovementInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        store = resolve_store_for_request(request)
        product = Product.objects.filter(pk=serializer.validated_data["product"], store=store).first()
        if not product:
            return Response({"detail": "Product not found in active store."}, status=status.HTTP_404_NOT_FOUND)

        tx = apply_stock_movement(
            product=product,
            quantity_delta=-serializer.validated_data["quantity"],
            transaction_type=InventoryTransaction.TYPE_STOCK_OUT,
            user=request.user,
            reference_type="ManualStockOut",
            note=serializer.validated_data["note"] or "Stock-out entry",
        )
        record_audit_log(
            actor=request.user,
            store=store,
            action="INVENTORY_STOCK_OUT",
            resource_type="Product",
            resource_id=product.id,
            summary=f"Stock-out {tx.quantity_delta} for {product.sku} (new stock: {tx.stock_after})",
            request=request,
        )
        return Response(InventoryTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)


class StockAdjustView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager"]

    def post(self, request):
        serializer = StockAdjustmentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        store = resolve_store_for_request(request)
        product = Product.objects.filter(pk=serializer.validated_data["product"], store=store).first()
        if not product:
            return Response({"detail": "Product not found in active store."}, status=status.HTTP_404_NOT_FOUND)

        delta = serializer.validated_data["quantity_delta"]
        if delta == 0:
            return Response({"detail": "Adjustment delta cannot be zero."}, status=status.HTTP_400_BAD_REQUEST)

        tx = apply_stock_movement(
            product=product,
            quantity_delta=delta,
            transaction_type=InventoryTransaction.TYPE_ADJUSTMENT,
            user=request.user,
            reference_type="Adjustment",
            note=serializer.validated_data["reason"],
        )
        return Response(InventoryTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)


class StockReconciliationView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager"]

    def get(self, request):
        store = resolve_store_for_request(request)
        qs = StockReconciliation.objects.filter(store=store).select_related("product", "reconciled_by")[:100]
        return Response(StockReconciliationSerializer(qs, many=True).data)

    @transaction.atomic
    def post(self, request):
        store = resolve_store_for_request(request)
        product_id = request.data.get("product")
        counted = request.data.get("counted_quantity")
        reason = request.data.get("reason", "Physical cycle count reconciliation")
        if product_id is None or counted is None:
            return Response(
                {"detail": "product and counted_quantity are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        counted_qty = int(counted)
        if counted_qty < 0:
            return Response({"detail": "Counted quantity cannot be negative."}, status=status.HTTP_400_BAD_REQUEST)

        product = Product.objects.select_for_update().filter(pk=product_id, store=store).first()
        if not product:
            return Response({"detail": "Product not found in active store."}, status=status.HTTP_404_NOT_FOUND)

        system_qty = product.current_stock
        variance = counted_qty - system_qty

        rec = StockReconciliation.objects.create(
            store=store,
            product=product,
            system_quantity=system_qty,
            counted_quantity=counted_qty,
            variance=variance,
            reason=reason,
            reconciled_by=request.user,
        )
        if variance != 0:
            apply_stock_movement(
                product=product,
                quantity_delta=variance,
                transaction_type=InventoryTransaction.TYPE_ADJUSTMENT,
                user=request.user,
                reference_type="Reconciliation",
                reference_id=str(rec.id),
                note=f"Cycle count reconciliation: {reason}",
            )
        return Response(StockReconciliationSerializer(rec).data, status=status.HTTP_201_CREATED)


class InventorySummaryView(APIView):
    """Valuation, alerts, expiring items, and inventory turnover metrics."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request)
        today = timezone.now().date()
        expiry_window = today + timedelta(days=30)
        since_30 = timezone.now() - timedelta(days=30)

        products = list(Product.objects.filter(store=store, is_active=True).select_related("category", "supplier"))

        total_cost_value = Decimal("0.00")
        total_retail_value = Decimal("0.00")
        total_units = 0
        low_stock = []
        out_of_stock = []
        overstock = []
        expiring_soon = []

        for p in products:
            total_units += max(0, p.current_stock)
            total_cost_value += Decimal(max(0, p.current_stock)) * p.purchase_price
            total_retail_value += Decimal(max(0, p.current_stock)) * p.selling_price

            item_summary = {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category.name,
                "supplier": p.supplier.name if p.supplier else None,
                "current_stock": p.current_stock,
                "minimum_stock": p.minimum_stock,
                "maximum_stock": p.maximum_stock,
                "expiry_date": p.expiry_date.isoformat() if p.expiry_date else None,
            }
            if p.current_stock <= 0:
                out_of_stock.append(item_summary)
            elif p.current_stock <= p.minimum_stock:
                low_stock.append(item_summary)
            elif p.current_stock > p.maximum_stock:
                overstock.append(item_summary)

            if p.expiry_date and p.expiry_date <= expiry_window:
                expiring_soon.append({**item_summary, "days_until_expiry": (p.expiry_date - today).days})

        cogs_30d = (
            SaleItem.objects.filter(sale__store=store, sale__sold_at__gte=since_30).aggregate(s=Sum("line_cogs"))["s"]
            or Decimal("0.00")
        )
        annualized_cogs = float(cogs_30d) * 12.0
        inv_cost_float = float(total_cost_value)
        turnover_ratio = round(annualized_cogs / inv_cost_float, 2) if inv_cost_float > 0 else 0.0
        days_of_inventory = round(365.0 / turnover_ratio, 1) if turnover_ratio > 0 else 0.0

        return Response(
            {
                "store_id": store.id,
                "total_skus": len(products),
                "total_units": total_units,
                "total_cost_valuation": round(inv_cost_float, 2),
                "total_retail_valuation": round(float(total_retail_value), 2),
                "potential_gross_profit": round(float(total_retail_value - total_cost_value), 2),
                "annualized_turnover_ratio": turnover_ratio,
                "days_of_inventory_on_hand": days_of_inventory,
                "low_stock_count": len(low_stock),
                "out_of_stock_count": len(out_of_stock),
                "overstock_count": len(overstock),
                "expiring_soon_count": len(expiring_soon),
                "low_stock_items": low_stock,
                "out_of_stock_items": out_of_stock,
                "overstock_items": overstock,
                "expiring_soon_items": sorted(expiring_soon, key=lambda x: x["days_until_expiry"]),
            }
        )
