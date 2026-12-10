"""Multi-format report generation (CSV, Excel XLSX, PDF) for all 8 RetailMind report types."""

import csv
import io
from datetime import timedelta
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate, TruncMonth, TruncWeek
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission
from apps.forecasting.models import ForecastResult, MLModelVersion
from apps.products.models import Product
from apps.profit_analytics.views import compute_product_performance_rows
from apps.recommendations.services import compute_product_recommendations
from apps.sales.models import Sale
from apps.stores.services import resolve_store_for_request


def build_report_payload(store, report_type: str, days: int = 30) -> tuple[str, list[str], list[list]]:
    """Assemble title, headers, and rows strictly from database records."""
    since_dt = timezone.now() - timedelta(days=days)

    if report_type == "daily_sales":
        rows = [
            [
                r["day"].isoformat() if r["day"] else "",
                r["orders"],
                round(float(r["revenue"] or 0), 2),
                round(float(r["cogs"] or 0), 2),
                round(float(r["profit"] or 0), 2),
            ]
            for r in Sale.objects.filter(store=store, sold_at__gte=since_dt)
            .annotate(day=TruncDate("sold_at"))
            .values("day")
            .annotate(orders=Count("id"), revenue=Sum("total_amount"), cogs=Sum("total_cogs"), profit=Sum("gross_profit"))
            .order_by("day")
        ]
        return "Daily Sales Report", ["Date", "Orders", "Total Revenue", "COGS", "Gross Profit"], rows

    if report_type == "weekly_sales":
        rows = [
            [
                r["week"].date().isoformat() if r["week"] else "",
                r["orders"],
                round(float(r["revenue"] or 0), 2),
                round(float(r["cogs"] or 0), 2),
                round(float(r["profit"] or 0), 2),
            ]
            for r in Sale.objects.filter(store=store, sold_at__gte=since_dt)
            .annotate(week=TruncWeek("sold_at"))
            .values("week")
            .annotate(orders=Count("id"), revenue=Sum("total_amount"), cogs=Sum("total_cogs"), profit=Sum("gross_profit"))
            .order_by("week")
        ]
        return "Weekly Sales Report", ["Week Starting", "Orders", "Total Revenue", "COGS", "Gross Profit"], rows

    if report_type == "monthly_sales":
        rows = [
            [
                r["month"].strftime("%Y-%m") if r["month"] else "",
                r["orders"],
                round(float(r["revenue"] or 0), 2),
                round(float(r["cogs"] or 0), 2),
                round(float(r["profit"] or 0), 2),
            ]
            for r in Sale.objects.filter(store=store)
            .annotate(month=TruncMonth("sold_at"))
            .values("month")
            .annotate(orders=Count("id"), revenue=Sum("total_amount"), cogs=Sum("total_cogs"), profit=Sum("gross_profit"))
            .order_by("month")
        ]
        return "Monthly Sales Report", ["Month", "Orders", "Total Revenue", "COGS", "Gross Profit"], rows

    if report_type == "product_performance":
        perf = compute_product_performance_rows(store, days=days)
        rows = [
            [
                r["sku"],
                r["name"],
                r["category"],
                r["units_sold"],
                r["revenue"],
                r["gross_profit"],
                f"{r['gross_margin_percent']}%",
                r["movement_class"],
                r["profit_tier"],
            ]
            for r in perf
        ]
        return (
            "Product Performance Report",
            ["SKU", "Product", "Category", "Units Sold", "Revenue", "Gross Profit", "Margin %", "Velocity", "Profit Tier"],
            rows,
        )

    if report_type == "profit":
        perf = sorted(compute_product_performance_rows(store, days=days), key=lambda x: -x["gross_profit"])
        rows = [
            [
                r["sku"],
                r["name"],
                r["category"],
                r["revenue"],
                r["cogs"],
                r["gross_profit"],
                f"{r['gross_margin_percent']}%",
            ]
            for r in perf
        ]
        return (
            "Gross Profit Report",
            ["SKU", "Product", "Category", "Revenue", "COGS", "Gross Profit", "Gross Margin %"],
            rows,
        )

    if report_type == "inventory_valuation":
        rows = [
            [
                p.sku,
                p.name,
                p.category.name,
                p.current_stock,
                float(p.purchase_price),
                float(p.selling_price),
                round(p.current_stock * float(p.purchase_price), 2),
                round(p.current_stock * float(p.selling_price), 2),
                p.stock_status,
            ]
            for p in Product.objects.filter(store=store, is_active=True).select_related("category")
        ]
        return (
            "Inventory Valuation Report",
            ["SKU", "Product", "Category", "Stock", "Unit Cost", "Sell Price", "Cost Value", "Retail Value", "Status"],
            rows,
        )

    if report_type == "demand_forecast":
        active_model = (
            MLModelVersion.objects.filter(store=store, is_active=True)
            .exclude(algorithm="movement_classifier")
            .first()
        )
        rows = []
        if active_model:
            agg = (
                ForecastResult.objects.filter(store=store, model_version=active_model, horizon_days__lte=30)
                .values("product_key", "product_name", "category_name")
                .annotate(
                    qty=Sum("predicted_quantity"),
                    low=Sum("lower_bound"),
                    high=Sum("upper_bound"),
                    rev=Sum("predicted_revenue"),
                    prof=Sum("predicted_profit"),
                )
                .order_by("-qty")
            )
            rows = [
                [
                    r["product_key"],
                    r["product_name"],
                    r["category_name"],
                    round(float(r["qty"] or 0), 1),
                    round(float(r["low"] or 0), 1),
                    round(float(r["high"] or 0), 1),
                    round(float(r["rev"] or 0), 2),
                    round(float(r["prof"] or 0), 2),
                ]
                for r in agg
            ]
        return (
            "30-Day Demand Forecasting Report",
            ["SKU", "Product", "Category", "Forecast Qty", "Lower Bound", "Upper Bound", "Expected Revenue", "Expected Gross Profit"],
            rows,
        )

    if report_type == "reorder_recommendations":
        recs = compute_product_recommendations(store, persist=False)
        rows = [
            [
                r["sku"],
                r["product_name"],
                r["status"],
                r["current_stock"],
                r["pending_purchase_qty"],
                r["reorder_point"],
                r["suggested_reorder_qty"],
                r["estimated_reorder_cost"],
                r["lead_time_days"],
            ]
            for r in recs
        ]
        return (
            "Smart Reorder Recommendations Report",
            ["SKU", "Product", "Action", "On Hand", "Pending PO", "Reorder Point", "Suggested Qty", "Est. Cost", "Lead Days"],
            rows,
        )

    raise ValueError(f"Unsupported report type: {report_type}")


class ReportPreviewView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request)
        report_type = request.query_params.get("type", "daily_sales")
        days = max(1, min(365, int(request.query_params.get("days", 30))))
        try:
            title, headers, rows = build_report_payload(store, report_type, days=days)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"title": title, "headers": headers, "rows": rows, "row_count": len(rows)})


class ReportExportView(APIView):
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request)
        report_type = request.query_params.get("type", "daily_sales")
        export_format = request.query_params.get("export", "csv").lower()
        days = max(1, min(365, int(request.query_params.get("days", 30))))

        try:
            title, headers, rows = build_report_payload(store, report_type, days=days)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        filename_base = f"retailmind_{report_type}_{timezone.now().strftime('%Y%m%d')}"

        if export_format == "csv":
            resp = HttpResponse(content_type="text/csv")
            resp["Content-Disposition"] = f'attachment; filename="{filename_base}.csv"'
            writer = csv.writer(resp)
            writer.writerow(headers)
            writer.writerows(rows)
            return resp

        if export_format in ("xlsx", "excel"):
            wb = Workbook()
            ws = wb.active
            ws.title = title[:31]
            ws.append([f"{title} — {store.name}"])
            ws.append([f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M UTC')}"])
            ws.append([])
            ws.append(headers)
            header_fill = PatternFill(start_color="1B4332", end_color="1B4332", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True)
            for cell in ws[4]:
                cell.fill = header_fill
                cell.font = header_font
            for row in rows:
                ws.append(row)
            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            resp = HttpResponse(
                buf.getvalue(),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            resp["Content-Disposition"] = f'attachment; filename="{filename_base}.xlsx"'
            return resp

        if export_format == "pdf":
            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=landscape(letter), topMargin=32, bottomMargin=32)
            styles = getSampleStyleSheet()
            elements = [
                Paragraph(f"<b>RetailMind — {title}</b>", styles["Title"]),
                Paragraph(f"Store: {store.name} | Generated: {timezone.now().strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]),
                Spacer(1, 14),
            ]
            table_data = [headers] + [[str(c) for c in r] for r in rows[:150]]
            table = Table(table_data, repeatRows=1)
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B4332")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8D2C5")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F6F1")]),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]
                )
            )
            elements.append(table)
            doc.build(elements)
            buf.seek(0)
            resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
            resp["Content-Disposition"] = f'attachment; filename="{filename_base}.pdf"'
            return resp

        return Response({"detail": "Unsupported export format. Use csv, xlsx, or pdf."}, status=status.HTTP_400_BAD_REQUEST)
