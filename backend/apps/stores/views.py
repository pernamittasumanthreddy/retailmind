"""Store views including multi-store comparison."""

from datetime import timedelta
from decimal import Decimal
from django.db.models import Count, F, Sum
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission
from apps.audit.services import record_audit_log
from .models import SystemSetting
from .serializers import StoreSerializer, SystemSettingSerializer
from .services import get_accessible_stores


class StoreViewSet(viewsets.ModelViewSet):
    """Manage retail stores scoped by role."""

    serializer_class = StoreSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner"]
    search_fields = ["name", "code", "city", "state"]
    ordering_fields = ["name", "created_at"]

    def get_queryset(self):
        return (
            get_accessible_stores(self.request.user)
            .annotate(product_count=Count("products", distinct=True))
            .order_by("name")
        )

    def perform_create(self, serializer):
        store = serializer.save()
        if not self.request.user.is_super_admin:
            self.request.user.assigned_stores.add(store)
            if not self.request.user.active_store:
                self.request.user.active_store = store
                self.request.user.save(update_fields=["active_store"])
        record_audit_log(
            actor=self.request.user,
            store=store,
            action="STORE_CREATED",
            resource_type="Store",
            resource_id=store.id,
            summary=f"Created store {store.name} ({store.code})",
            request=self.request,
        )

    def perform_update(self, serializer):
        store = serializer.save()
        record_audit_log(
            actor=self.request.user,
            store=store,
            action="STORE_UPDATED",
            resource_type="Store",
            resource_id=store.id,
            summary=f"Updated store {store.name} ({store.code})",
            request=self.request,
        )

    def destroy(self, request, *args, **kwargs):
        if not request.user.is_super_admin:
            return Response(
                {"detail": "Only Super Admins can delete stores."},
                status=status.HTTP_403_FORBIDDEN,
            )
        store = self.get_object()
        record_audit_log(
            actor=request.user,
            store=store,
            action="STORE_DELETED",
            resource_type="Store",
            resource_id=store.id,
            summary=f"Deleted store {store.name} ({store.code})",
            request=request,
        )
        return super().destroy(request, *args, **kwargs)


class MultiStoreComparisonView(APIView):
    """Compare real database KPIs across all stores accessible to the user."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        since = timezone.now() - timedelta(days=max(1, min(days, 365)))
        stores = get_accessible_stores(request.user)

        from apps.products.models import Product
        from apps.sales.models import Sale

        comparison = []
        for store in stores:
            sales_agg = Sale.objects.filter(
                store=store,
                sold_at__gte=since,
            ).aggregate(
                revenue=Sum("total_amount"),
                cogs=Sum("total_cogs"),
                gross_profit=Sum("gross_profit"),
                order_count=Count("id"),
            )
            products_qs = Product.objects.filter(store=store, is_active=True)
            product_count = products_qs.count()
            low_stock_count = products_qs.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock")).count()
            out_of_stock_count = products_qs.filter(current_stock__lte=0).count()
            inv_val = Decimal("0.00")
            for p in products_qs.only("current_stock", "purchase_price"):
                inv_val += Decimal(p.current_stock) * p.purchase_price

            revenue = float(sales_agg["revenue"] or 0)
            gross_profit = float(sales_agg["gross_profit"] or 0)
            margin = round((gross_profit / revenue) * 100, 2) if revenue > 0 else 0.0

            comparison.append(
                {
                    "store_id": store.id,
                    "store_code": store.code,
                    "store_name": store.name,
                    "city": store.city,
                    "revenue": round(revenue, 2),
                    "cogs": round(float(sales_agg["cogs"] or 0), 2),
                    "gross_profit": round(gross_profit, 2),
                    "gross_margin_percent": margin,
                    "order_count": sales_agg["order_count"] or 0,
                    "product_count": product_count,
                    "low_stock_count": low_stock_count,
                    "out_of_stock_count": out_of_stock_count,
                    "inventory_value": round(float(inv_val), 2),
                }
            )
        return Response({"days": days, "stores": comparison})


class SystemSettingViewSet(viewsets.ModelViewSet):
    """Super Admin system configuration endpoints."""

    queryset = SystemSetting.objects.all()
    serializer_class = SystemSettingSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner"]
    write_roles = ["super_admin"]
    lookup_field = "key"

    def perform_create(self, serializer):
        setting = serializer.save(updated_by=self.request.user)
        record_audit_log(
            actor=self.request.user,
            action="SETTING_CREATED",
            resource_type="SystemSetting",
            resource_id=setting.key,
            summary=f"Created system setting {setting.key}",
            request=self.request,
        )

    def perform_update(self, serializer):
        setting = serializer.save(updated_by=self.request.user)
        record_audit_log(
            actor=self.request.user,
            action="SETTING_UPDATED",
            resource_type="SystemSetting",
            resource_id=setting.key,
            summary=f"Updated system setting {setting.key}",
            request=self.request,
        )
