"""Notification serializers and alert scan endpoints."""

from datetime import timedelta
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission, StoreScopedMixin
from apps.forecasting.models import ForecastResult, MLModelVersion
from apps.inventory.services import evaluate_product_stock_alerts
from apps.products.models import Product
from apps.sales.models import SaleItem
from apps.stores.services import resolve_store_for_request
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="related_product.name", read_only=True, default=None)
    product_sku = serializers.CharField(source="related_product.sku", read_only=True, default=None)

    class Meta:
        model = Notification
        fields = [
            "id",
            "store",
            "alert_type",
            "severity",
            "title",
            "message",
            "related_product",
            "product_name",
            "product_sku",
            "is_read",
            "created_at",
        ]


def run_store_alert_scan(store) -> int:
    """Evaluate stock, expiry, margin, declining sales, and demand spikes into database alerts."""
    created_count = 0
    today = timezone.now().date()
    expiry_cutoff = today + timedelta(days=14)
    now = timezone.now()
    recent_start = now - timedelta(days=14)
    prior_start = now - timedelta(days=28)

    recent_sales = {
        r["product_id"]: int(r["u"] or 0)
        for r in SaleItem.objects.filter(sale__store=store, sale__sold_at__gte=recent_start)
        .values("product_id")
        .annotate(u=Sum("quantity"))
    }
    prior_sales = {
        r["product_id"]: int(r["u"] or 0)
        for r in SaleItem.objects.filter(
            sale__store=store,
            sale__sold_at__gte=prior_start,
            sale__sold_at__lt=recent_start,
        )
        .values("product_id")
        .annotate(u=Sum("quantity"))
    }

    active_model = (
        MLModelVersion.objects.filter(store=store, is_active=True)
        .exclude(algorithm="movement_classifier")
        .first()
    )
    forecast_14d = {}
    if active_model:
        forecast_14d = {
            r["product_key"]: float(r["q"] or 0)
            for r in ForecastResult.objects.filter(
                store=store,
                model_version=active_model,
                horizon_days__lte=14,
            )
            .values("product_key")
            .annotate(q=Sum("predicted_quantity"))
        }

    def _create_if_new(product, alert_type, severity, title, message):
        nonlocal created_count
        exists = Notification.objects.filter(
            store=store,
            related_product=product,
            alert_type=alert_type,
            is_read=False,
        ).exists()
        if not exists:
            Notification.objects.create(
                store=store,
                alert_type=alert_type,
                severity=severity,
                title=title,
                message=message,
                related_product=product,
            )
            created_count += 1

    for p in Product.objects.filter(store=store, is_active=True):
        before = Notification.objects.filter(store=store, related_product=p, is_read=False).count()
        evaluate_product_stock_alerts(p)
        after = Notification.objects.filter(store=store, related_product=p, is_read=False).count()
        created_count += max(0, after - before)

        if p.expiry_date and p.expiry_date <= expiry_cutoff:
            days_left = (p.expiry_date - today).days
            sev = Notification.SEVERITY_CRITICAL if days_left <= 3 else Notification.SEVERITY_WARNING
            _create_if_new(
                p,
                Notification.ALERT_UPCOMING_EXPIRY,
                sev,
                f"Upcoming expiry: {p.name}",
                f"SKU {p.sku} expires on {p.expiry_date.isoformat()} ({days_left} days remaining).",
            )

        if p.gross_margin_percent < 15.0:
            _create_if_new(
                p,
                Notification.ALERT_LOW_MARGIN,
                Notification.SEVERITY_WARNING,
                f"Low profit margin: {p.name}",
                f"SKU {p.sku} carries a gross margin of {p.gross_margin_percent}% (below 15% threshold).",
            )

        rec_qty = recent_sales.get(p.id, 0)
        pri_qty = prior_sales.get(p.id, 0)
        if pri_qty >= 10 and rec_qty < pri_qty * 0.65:
            _create_if_new(
                p,
                Notification.ALERT_DECLINING_SALES,
                Notification.SEVERITY_WARNING,
                f"Declining sales: {p.name}",
                f"14-day unit sales dropped from {pri_qty} to {rec_qty} (-{round((1 - rec_qty/pri_qty)*100, 1)}%).",
            )

        pred_14 = forecast_14d.get(p.sku, 0.0)
        if rec_qty >= 5 and pred_14 > rec_qty * 1.4:
            _create_if_new(
                p,
                Notification.ALERT_DEMAND_SPIKE,
                Notification.SEVERITY_INFO,
                f"Demand surge forecasted: {p.name}",
                f"Next 14-day forecast ({pred_14:.1f} units) is >40% above recent 14-day sales ({rec_qty} units).",
            )

    return created_count


class NotificationViewSet(StoreScopedMixin, viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    filterset_fields = ["alert_type", "severity", "is_read", "store"]

    def get_queryset(self):
        return self.get_store_queryset(Notification.objects.select_related("related_product", "store"))

    @action(detail=True, methods=["post"], url_path="mark-read")
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notif).data)

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request):
        count = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"marked_read": count})


class ScanAlertsView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def post(self, request):
        store = resolve_store_for_request(request)
        created = run_store_alert_scan(store)
        return Response({"new_alerts_created": created})
