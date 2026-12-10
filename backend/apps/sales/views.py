"""Sales views, invoice generation, CSV export, and Business Overview analytics."""

import csv
import io
from datetime import datetime, timedelta
from decimal import Decimal
from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission, StoreScopedMixin
from apps.audit.services import record_audit_log
from apps.products.models import Product
from apps.stores.services import resolve_store_for_request
from .models import Sale, SaleItem
from .serializers import SaleCreateSerializer, SaleSerializer


def _parse_date_range(request):
    preset = request.query_params.get("range", "30d")
    now = timezone.now()
    if preset == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif preset == "7d":
        start = now - timedelta(days=7)
        end = now
    elif preset == "90d":
        start = now - timedelta(days=90)
        end = now
    elif preset == "custom":
        start_str = request.query_params.get("start_date")
        end_str = request.query_params.get("end_date")
        start = timezone.make_aware(datetime.strptime(start_str, "%Y-%m-%d")) if start_str else now - timedelta(days=30)
        end = (
            timezone.make_aware(datetime.strptime(end_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59))
            if end_str
            else now
        )
    else:
        start = now - timedelta(days=30)
        end = now
    return start, end, preset


class SaleViewSet(StoreScopedMixin, viewsets.ModelViewSet):
    serializer_class = SaleSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner", "sales_analyst"]
    search_fields = ["invoice_number", "customer_name", "customer_email"]
    filterset_fields = ["payment_status", "payment_method", "store"]
    ordering_fields = ["sold_at", "total_amount", "gross_profit"]

    def get_queryset(self):
        base = Sale.objects.select_related("store", "created_by").prefetch_related("items__product__category")
        qs = self.get_store_queryset(base)
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        if start_date:
            qs = qs.filter(sold_at__date__gte=start_date)
        if end_date:
            qs = qs.filter(sold_at__date__lte=end_date)
        return qs.order_by("-sold_at", "-id")

    def create(self, request, *args, **kwargs):
        store = resolve_store_for_request(request)
        serializer = SaleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sale = serializer.save(resolved_store=store, created_by=request.user)
        record_audit_log(
            actor=request.user,
            store=store,
            action="SALE_CREATED",
            resource_type="Sale",
            resource_id=sale.id,
            summary=f"Recorded sale {sale.invoice_number} total ${sale.total_amount} (GP ${sale.gross_profit})",
            request=request,
        )
        return Response(SaleSerializer(sale).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["patch"], url_path="payment-status")
    def update_payment_status(self, request, pk=None):
        sale = self.get_object()
        new_status = request.data.get("payment_status")
        valid_statuses = dict(Sale.PAYMENT_STATUS_CHOICES)
        if new_status not in valid_statuses:
            return Response({"detail": "Invalid payment status."}, status=status.HTTP_400_BAD_REQUEST)
        sale.payment_status = new_status
        sale.save(update_fields=["payment_status"])
        return Response(SaleSerializer(sale).data)

    @action(detail=True, methods=["get"])
    def invoice(self, request, pk=None):
        sale = self.get_object()
        output_format = request.query_params.get("export", "json")
        if output_format == "pdf":
            buffer = io.BytesIO()
            pdf = canvas.Canvas(buffer, pagesize=letter)
            width, height = letter
            y = height - 50

            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(50, y, f"RetailMind Tax Invoice — {sale.store.name}")
            y -= 24
            pdf.setFont("Helvetica", 10)
            pdf.drawString(50, y, f"Invoice #: {sale.invoice_number}   Date: {sale.sold_at.strftime('%Y-%m-%d %H:%M')}")
            y -= 16
            pdf.drawString(50, y, f"Customer: {sale.customer_name}   Payment: {sale.get_payment_status_display()} ({sale.get_payment_method_display()})")
            y -= 28

            pdf.setFont("Helvetica-Bold", 10)
            pdf.drawString(50, y, "SKU")
            pdf.drawString(130, y, "Product")
            pdf.drawString(340, y, "Qty")
            pdf.drawString(390, y, "Unit Price")
            pdf.drawString(480, y, "Line Total")
            y -= 10
            pdf.line(50, y, 560, y)
            y -= 16

            pdf.setFont("Helvetica", 10)
            for item in sale.items.select_related("product").all():
                if y < 90:
                    pdf.showPage()
                    y = height - 50
                pdf.drawString(50, y, item.product.sku[:14])
                pdf.drawString(130, y, item.product.name[:34])
                pdf.drawString(340, y, str(item.quantity))
                pdf.drawString(390, y, f"{sale.store.currency_symbol}{item.unit_selling_price:.2f}")
                pdf.drawString(480, y, f"{sale.store.currency_symbol}{item.line_subtotal:.2f}")
                y -= 16

            y -= 12
            pdf.line(330, y, 560, y)
            y -= 18
            pdf.drawString(350, y, f"Subtotal: {sale.store.currency_symbol}{sale.subtotal:.2f}")
            y -= 15
            pdf.drawString(350, y, f"Discount: -{sale.store.currency_symbol}{sale.discount_amount:.2f}")
            y -= 15
            pdf.drawString(350, y, f"Tax: {sale.store.currency_symbol}{sale.tax_amount:.2f}")
            y -= 18
            pdf.setFont("Helvetica-Bold", 12)
            pdf.drawString(350, y, f"Total: {sale.store.currency_symbol}{sale.total_amount:.2f}")

            pdf.save()
            buffer.seek(0)
            resp = HttpResponse(buffer.getvalue(), content_type="application/pdf")
            resp["Content-Disposition"] = f'attachment; filename="{sale.invoice_number}.pdf"'
            return resp

        return Response(SaleSerializer(sale).data)

    @action(detail=False, methods=["get"], url_path="export-csv")
    def export_csv(self, request):
        qs = self.filter_queryset(self.get_queryset())
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="retailmind_sales_report.csv"'
        writer = csv.writer(response)
        writer.writerow([
            "invoice_number",
            "sold_at",
            "customer_name",
            "subtotal",
            "discount_amount",
            "tax_amount",
            "total_amount",
            "total_cogs",
            "gross_profit",
            "gross_margin_percent",
            "payment_status",
            "payment_method",
        ])
        for s in qs:
            writer.writerow([
                s.invoice_number,
                s.sold_at.isoformat(),
                s.customer_name,
                s.subtotal,
                s.discount_amount,
                s.tax_amount,
                s.total_amount,
                s.total_cogs,
                s.gross_profit,
                s.gross_margin_percent,
                s.payment_status,
                s.payment_method,
            ])
        return response


class BusinessOverviewView(APIView):
    """Database-driven Module 1 Business Overview dashboard endpoint."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request)
        start_dt, end_dt, preset = _parse_date_range(request)

        sales_qs = Sale.objects.filter(
            store=store,
            sold_at__gte=start_dt,
            sold_at__lte=end_dt,
        ).exclude(payment_status=Sale.PAYMENT_REFUNDED)

        agg = sales_qs.aggregate(
            total_orders=Count("id"),
            subtotal_sum=Sum("subtotal"),
            discount_sum=Sum("discount_amount"),
            total_revenue=Sum("total_amount"),
            total_cogs=Sum("total_cogs"),
            gross_profit=Sum("gross_profit"),
        )
        net_revenue = float((agg["subtotal_sum"] or Decimal("0")) - (agg["discount_sum"] or Decimal("0")))
        total_revenue = float(agg["total_revenue"] or 0)
        gross_profit = float(agg["gross_profit"] or 0)
        gross_margin = round((gross_profit / net_revenue) * 100, 2) if net_revenue > 0 else 0.0

        units_sold = (
            SaleItem.objects.filter(sale__in=sales_qs).aggregate(u=Sum("quantity"))["u"] or 0
        )

        products_qs = Product.objects.filter(store=store, is_active=True).select_related("category")
        total_products = products_qs.count()
        low_stock_products = products_qs.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock")).count()
        out_of_stock_products = products_qs.filter(current_stock__lte=0).count()

        inventory_value = Decimal("0.00")
        for stock_qty, cost_price in products_qs.values_list("current_stock", "purchase_price"):
            inventory_value += Decimal(max(0, stock_qty)) * cost_price

        daily_trends = list(
            sales_qs.annotate(day=TruncDate("sold_at"))
            .values("day")
            .annotate(
                revenue=Sum("total_amount"),
                gross_profit=Sum("gross_profit"),
                orders=Count("id"),
            )
            .order_by("day")
        )
        daily_series = [
            {
                "date": row["day"].isoformat() if row["day"] else "",
                "revenue": round(float(row["revenue"] or 0), 2),
                "gross_profit": round(float(row["gross_profit"] or 0), 2),
                "orders": row["orders"],
            }
            for row in daily_trends
        ]

        monthly_since = timezone.now() - timedelta(days=365)
        monthly_trends = list(
            Sale.objects.filter(store=store, sold_at__gte=monthly_since)
            .exclude(payment_status=Sale.PAYMENT_REFUNDED)
            .annotate(month=TruncMonth("sold_at"))
            .values("month")
            .annotate(
                revenue=Sum("total_amount"),
                gross_profit=Sum("gross_profit"),
                cogs=Sum("total_cogs"),
                orders=Count("id"),
            )
            .order_by("month")
        )
        monthly_series = [
            {
                "month": row["month"].strftime("%Y-%m") if row["month"] else "",
                "revenue": round(float(row["revenue"] or 0), 2),
                "gross_profit": round(float(row["gross_profit"] or 0), 2),
                "cogs": round(float(row["cogs"] or 0), 2),
                "orders": row["orders"],
            }
            for row in monthly_trends
        ]

        category_perf = list(
            SaleItem.objects.filter(sale__in=sales_qs)
            .values("product__category__name")
            .annotate(
                revenue=Sum("line_subtotal"),
                cogs=Sum("line_cogs"),
                gross_profit=Sum("line_profit"),
                units_sold=Sum("quantity"),
            )
            .order_by("-revenue")
        )
        category_series = [
            {
                "category": row["product__category__name"] or "Uncategorized",
                "revenue": round(float(row["revenue"] or 0), 2),
                "gross_profit": round(float(row["gross_profit"] or 0), 2),
                "units_sold": row["units_sold"] or 0,
                "margin_percent": round(
                    (float(row["gross_profit"] or 0) / float(row["revenue"])) * 100, 2
                )
                if (row["revenue"] or 0) > 0
                else 0.0,
            }
            for row in category_perf
        ]

        product_sales_map = {
            row["product_id"]: row
            for row in SaleItem.objects.filter(sale__in=sales_qs)
            .values("product_id")
            .annotate(
                units_sold=Sum("quantity"),
                revenue=Sum("line_subtotal"),
                gross_profit=Sum("line_profit"),
            )
        }

        ranked_products = []
        for p in products_qs:
            stats = product_sales_map.get(p.id, {})
            ranked_products.append(
                {
                    "id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "category": p.category.name,
                    "current_stock": p.current_stock,
                    "units_sold": int(stats.get("units_sold") or 0),
                    "revenue": round(float(stats.get("revenue") or 0), 2),
                    "gross_profit": round(float(stats.get("gross_profit") or 0), 2),
                }
            )

        best_selling = sorted(ranked_products, key=lambda x: (-x["units_sold"], -x["revenue"]))[:8]
        slow_moving = sorted(ranked_products, key=lambda x: (x["units_sold"], -x["current_stock"]))[:8]

        return Response(
            {
                "store": {"id": store.id, "name": store.name, "currency_symbol": store.currency_symbol},
                "range": preset,
                "start_date": start_dt.date().isoformat(),
                "end_date": end_dt.date().isoformat(),
                "kpis": {
                    "total_orders": agg["total_orders"] or 0,
                    "total_units_sold": units_sold,
                    "total_revenue": round(total_revenue, 2),
                    "net_revenue": round(net_revenue, 2),
                    "total_cogs": round(float(agg["total_cogs"] or 0), 2),
                    "gross_profit": round(gross_profit, 2),
                    "gross_profit_margin": gross_margin,
                    "total_inventory_value": round(float(inventory_value), 2),
                    "total_products": total_products,
                    "low_stock_products": low_stock_products,
                    "out_of_stock_products": out_of_stock_products,
                },
                "daily_sales_trends": daily_series,
                "monthly_revenue_trends": monthly_series,
                "category_performance": category_series,
                "best_selling_products": best_selling,
                "slow_moving_products": slow_moving,
            }
        )
