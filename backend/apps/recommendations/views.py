"""Inventory recommendation & reorder simulation API views."""

from rest_framework import serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission, StoreScopedMixin
from apps.audit.services import record_audit_log
from apps.stores.services import resolve_store_for_request
from .models import InventoryRecommendation
from .services import compute_product_recommendations


class InventoryRecommendationSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    category = serializers.CharField(source="product.category.name", read_only=True)
    supplier_name = serializers.CharField(source="product.supplier.name", read_only=True, default=None)
    unit_cost = serializers.DecimalField(source="product.purchase_price", max_digits=12, decimal_places=2, read_only=True)
    estimated_reorder_cost = serializers.SerializerMethodField()

    class Meta:
        model = InventoryRecommendation
        fields = [
            "id",
            "store",
            "product",
            "sku",
            "product_name",
            "category",
            "supplier_name",
            "unit_cost",
            "status",
            "current_stock",
            "pending_purchase_qty",
            "avg_daily_sales",
            "forecasted_lead_time_demand",
            "safety_stock",
            "reorder_point",
            "target_stock",
            "suggested_reorder_qty",
            "estimated_reorder_cost",
            "lead_time_days",
            "explanation",
            "movement_class",
            "profitability_class",
            "generated_at",
        ]

    def get_estimated_reorder_cost(self, obj):
        return round(obj.suggested_reorder_qty * float(obj.product.purchase_price), 2)


class InventoryRecommendationViewSet(StoreScopedMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = InventoryRecommendationSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    filterset_fields = ["status", "movement_class", "profitability_class", "store"]
    search_fields = ["product__name", "product__sku", "explanation"]

    def get_queryset(self):
        base = InventoryRecommendation.objects.select_related("product__category", "product__supplier", "store")
        return self.get_store_queryset(base)


class GenerateRecommendationsView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def post(self, request):
        store = resolve_store_for_request(request)
        coverage_days = max(3, min(60, int(request.data.get("coverage_days", 14))))
        safety_factor = max(0.1, min(2.0, float(request.data.get("safety_factor", 0.5))))
        rows = compute_product_recommendations(
            store,
            coverage_days=coverage_days,
            safety_factor=safety_factor,
            persist=True,
        )
        record_audit_log(
            actor=request.user,
            store=store,
            action="RECOMMENDATIONS_GENERATED",
            resource_type="InventoryRecommendation",
            summary=f"Generated {len(rows)} smart inventory recommendations",
            request=request,
        )
        return Response({"count": len(rows), "recommendations": rows})


class ReorderSimulationView(APIView):
    """Non-destructive reorder policy simulator (lead time, safety factor, target coverage days)."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def post(self, request):
        store = resolve_store_for_request(request)
        coverage_days = max(3, min(60, int(request.data.get("coverage_days", 14))))
        safety_factor = max(0.1, min(2.0, float(request.data.get("safety_factor", 0.5))))
        lead_time_override = request.data.get("lead_time_days")
        lead_time_int = max(1, min(45, int(lead_time_override))) if lead_time_override else None

        rows = compute_product_recommendations(
            store,
            coverage_days=coverage_days,
            safety_factor=safety_factor,
            lead_time_override=lead_time_int,
            persist=False,
        )
        total_units_to_order = sum(r["suggested_reorder_qty"] for r in rows)
        total_capital_required = round(sum(r["estimated_reorder_cost"] for r in rows), 2)
        stockout_risk_count = sum(1 for r in rows if r["status"] in ("stockout_warning", "reorder_now"))
        return Response(
            {
                "parameters": {
                    "coverage_days": coverage_days,
                    "safety_factor": safety_factor,
                    "lead_time_days": lead_time_int,
                },
                "summary": {
                    "total_units_to_order": total_units_to_order,
                    "total_capital_required": total_capital_required,
                    "skus_needing_reorder": stockout_risk_count,
                },
                "simulated_items": rows,
            }
        )
