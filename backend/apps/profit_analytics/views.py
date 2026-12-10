"""Profit intelligence, product performance classification, and What-If scenario analysis views."""

from datetime import timedelta
import joblib
import pandas as pd
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission
from apps.forecasting.models import ForecastResult, HistoricalSale, MLModelVersion
from apps.products.models import Product
from apps.sales.models import SaleItem
from apps.stores.services import resolve_store_for_request


def compute_product_performance_rows(store, days: int = 30):
    """Compute product-wise revenue, COGS, gross profit, margin, and multi-axis classification."""
    since_dt = timezone.now() - timedelta(days=days)
    since_date = since_dt.date()

    products = list(Product.objects.filter(store=store, is_active=True).select_related("category"))

    # Combine live SaleItem and HistoricalSale within the window (preferring SaleItem if present)
    live_agg = {
        r["product_id"]: r
        for r in SaleItem.objects.filter(sale__store=store, sale__sold_at__gte=since_dt)
        .values("product_id")
        .annotate(
            units=Sum("quantity"),
            revenue=Sum("line_subtotal"),
            cogs=Sum("line_cogs"),
            profit=Sum("line_profit"),
        )
    }

    hist_agg = {
        r["external_product_id"]: r
        for r in HistoricalSale.objects.filter(store=store, sale_date__gte=since_date)
        .values("external_product_id")
        .annotate(units=Sum("quantity_sold"))
    }

    # Optional ML Movement Classifier
    clf_bundle = None
    clf_mv = MLModelVersion.objects.filter(store=store, algorithm="movement_classifier").order_by("-trained_at").first()
    if clf_mv:
        try:
            clf_bundle = joblib.load(clf_mv.artifact_path)
        except Exception:
            clf_bundle = None

    rows = []
    for p in products:
        live = live_agg.get(p.id)
        if live and (live["units"] or 0) > 0:
            units = int(live["units"])
            revenue = float(live["revenue"] or 0)
            cogs = float(live["cogs"] or 0)
            gross_profit = float(live["profit"] or 0)
        else:
            hist = hist_agg.get(p.sku)
            units = int(hist["units"]) if hist else 0
            revenue = round(units * float(p.selling_price), 2)
            cogs = round(units * float(p.purchase_price), 2)
            gross_profit = round(revenue - cogs, 2)

        margin_pct = round((gross_profit / revenue) * 100, 2) if revenue > 0 else p.gross_margin_percent
        avg_daily = round(units / max(1, days), 2)

        # Transparent rule-based velocity & demand tier
        if units == 0:
            movement = "non_moving"
        elif avg_daily < 1.5:
            movement = "slow_moving"
        elif avg_daily < 5.0:
            movement = "moderate_moving"
        else:
            movement = "fast_moving"

        ml_movement = movement
        if clf_bundle and units > 0:
            try:
                feat_df = pd.DataFrame(
                    [
                        {
                            "avg_daily_qty": avg_daily,
                            "std_daily_qty": avg_daily * 0.35,
                            "avg_price": float(p.selling_price),
                            "margin_pct": margin_pct,
                            "promo_ratio": 0.08,
                        }
                    ]
                )[clf_bundle["features"]]
                ml_movement = str(clf_bundle["classifier"].predict(feat_df)[0])
            except Exception:
                ml_movement = movement

        profit_tier = (
            "loss_making"
            if gross_profit < 0 or p.selling_price < p.purchase_price
            else ("low_profit" if margin_pct < 20.0 else "high_profit")
        )
        demand_tier = "high_demand" if avg_daily >= 4.0 else "low_demand"

        rows.append(
            {
                "product_id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category.name,
                "purchase_price": float(p.purchase_price),
                "selling_price": float(p.selling_price),
                "current_stock": p.current_stock,
                "units_sold": units,
                "avg_daily_sales": avg_daily,
                "revenue": round(revenue, 2),
                "cogs": round(cogs, 2),
                "gross_profit": round(gross_profit, 2),
                "gross_margin_percent": margin_pct,
                "movement_class": movement,
                "ml_movement_class": ml_movement,
                "profit_tier": profit_tier,
                "demand_tier": demand_tier,
                "is_best_seller": False,
            }
        )

    # Flag top 20% by units & profit as Best Sellers
    sorted_by_units = sorted(rows, key=lambda r: (-r["units_sold"], -r["gross_profit"]))
    top_n = max(1, len(sorted_by_units) // 5) if sorted_by_units else 0
    for item in sorted_by_units[:top_n]:
        if item["units_sold"] > 0:
            item["is_best_seller"] = True

    return rows


class ProfitSummaryView(APIView):
    """Module 6 & Module 8: Gross profit intelligence and product performance classification."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request)
        days = int(request.query_params.get("days", 30))
        days = max(1, min(days, 365))

        product_rows = compute_product_performance_rows(store, days=days)
        total_revenue = round(sum(r["revenue"] for r in product_rows), 2)
        total_cogs = round(sum(r["cogs"] for r in product_rows), 2)
        total_gross_profit = round(sum(r["gross_profit"] for r in product_rows), 2)
        overall_margin = round((total_gross_profit / total_revenue) * 100, 2) if total_revenue > 0 else 0.0

        # Category-wise breakdown
        cat_map: dict[str, dict] = {}
        for r in product_rows:
            c = r["category"]
            entry = cat_map.setdefault(
                c,
                {"category": c, "revenue": 0.0, "cogs": 0.0, "gross_profit": 0.0, "units_sold": 0, "product_count": 0},
            )
            entry["revenue"] += r["revenue"]
            entry["cogs"] += r["cogs"]
            entry["gross_profit"] += r["gross_profit"]
            entry["units_sold"] += r["units_sold"]
            entry["product_count"] += 1

        category_breakdown = []
        for entry in cat_map.values():
            rev = entry["revenue"]
            gp = entry["gross_profit"]
            category_breakdown.append(
                {
                    **entry,
                    "revenue": round(rev, 2),
                    "cogs": round(entry["cogs"], 2),
                    "gross_profit": round(gp, 2),
                    "gross_margin_percent": round((gp / rev) * 100, 2) if rev > 0 else 0.0,
                }
            )
        category_breakdown.sort(key=lambda x: -x["gross_profit"])

        # Forecasted revenue & profit from active ML model
        active_model = (
            MLModelVersion.objects.filter(store=store, is_active=True)
            .exclude(algorithm="movement_classifier")
            .first()
        )
        forecast_summary = {"expected_revenue_30d": 0.0, "expected_profit_30d": 0.0, "monthly_forecast": []}
        if active_model:
            f_qs = ForecastResult.objects.filter(store=store, model_version=active_model, horizon_days__lte=30)
            agg_f = f_qs.aggregate(rev=Sum("predicted_revenue"), prof=Sum("predicted_profit"))
            forecast_summary["expected_revenue_30d"] = round(float(agg_f["rev"] or 0), 2)
            forecast_summary["expected_profit_30d"] = round(float(agg_f["prof"] or 0), 2)
            monthly_f = list(
                f_qs.annotate(month=TruncMonth("forecast_date"))
                .values("month")
                .annotate(revenue=Sum("predicted_revenue"), profit=Sum("predicted_profit"))
                .order_by("month")
            )
            forecast_summary["monthly_forecast"] = [
                {
                    "month": m["month"].strftime("%Y-%m") if m["month"] else "",
                    "expected_revenue": round(float(m["revenue"] or 0), 2),
                    "expected_gross_profit": round(float(m["profit"] or 0), 2),
                }
                for m in monthly_f
            ]

        high_profit = sorted([r for r in product_rows if r["gross_profit"] > 0], key=lambda x: -x["gross_profit"])[:10]
        low_margin = sorted([r for r in product_rows if 0 <= r["gross_margin_percent"] < 20.0], key=lambda x: x["gross_margin_percent"])
        loss_making = [r for r in product_rows if r["gross_profit"] < 0 or r["selling_price"] < r["purchase_price"]]

        return Response(
            {
                "days": days,
                "accounting_note": "Gross Profit excludes operating expenses (rent, payroll, utilities). Net profit is not claimed.",
                "summary": {
                    "revenue": total_revenue,
                    "cogs": total_cogs,
                    "gross_profit": total_gross_profit,
                    "gross_margin_percent": overall_margin,
                },
                "forecast_profit": forecast_summary,
                "category_breakdown": category_breakdown,
                "products": sorted(product_rows, key=lambda x: -x["gross_profit"]),
                "high_profit_products": high_profit,
                "low_margin_products": low_margin,
                "loss_making_products": loss_making,
            }
        )


class WhatIfScenarioView(APIView):
    """Non-destructive price, discount, and cost What-If business simulator."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def post(self, request):
        store = resolve_store_for_request(request)
        product_id = request.data.get("product_id")
        price_change_pct = float(request.data.get("price_change_percent", 0))
        discount_pct = float(request.data.get("discount_percent", 0))
        cost_change_pct = float(request.data.get("cost_change_percent", 0))
        elasticity = float(request.data.get("demand_elasticity", -1.1))
        horizon_days = max(7, min(90, int(request.data.get("horizon_days", 30))))

        if discount_pct < 0 or discount_pct > 80:
            return Response({"detail": "discount_percent must be between 0 and 80."}, status=status.HTTP_400_BAD_REQUEST)

        rows = compute_product_performance_rows(store, days=30)
        if product_id:
            rows = [r for r in rows if r["product_id"] == int(product_id)]
            if not rows:
                return Response({"detail": "Product not found in active store."}, status=status.HTTP_404_NOT_FOUND)

        scale_factor = horizon_days / 30.0
        base_units = 0.0
        base_rev = 0.0
        base_cogs = 0.0
        scen_units = 0.0
        scen_rev = 0.0
        scen_cogs = 0.0
        item_breakdown = []

        for r in rows:
            u_base = r["units_sold"] * scale_factor if r["units_sold"] > 0 else r["avg_daily_sales"] * horizon_days
            p_base = r["selling_price"]
            c_base = r["purchase_price"]

            effective_sell = p_base * (1.0 + price_change_pct / 100.0) * (1.0 - discount_pct / 100.0)
            effective_cost = c_base * (1.0 + cost_change_pct / 100.0)
            net_price_delta_pct = ((effective_sell - p_base) / p_base) if p_base > 0 else 0.0
            demand_multiplier = max(0.1, 1.0 + elasticity * net_price_delta_pct)
            u_scen = u_base * demand_multiplier

            r_b = u_base * p_base
            c_b = u_base * c_base
            r_s = u_scen * effective_sell
            c_s = u_scen * effective_cost

            base_units += u_base
            base_rev += r_b
            base_cogs += c_b
            scen_units += u_scen
            scen_rev += r_s
            scen_cogs += c_s

            item_breakdown.append(
                {
                    "product_id": r["product_id"],
                    "sku": r["sku"],
                    "name": r["name"],
                    "baseline_units": round(u_base, 1),
                    "scenario_units": round(u_scen, 1),
                    "baseline_gross_profit": round(r_b - c_b, 2),
                    "scenario_gross_profit": round(r_s - c_s, 2),
                }
            )

        base_gp = base_rev - base_cogs
        scen_gp = scen_rev - scen_cogs
        return Response(
            {
                "horizon_days": horizon_days,
                "assumptions": {
                    "price_change_percent": price_change_pct,
                    "discount_percent": discount_pct,
                    "cost_change_percent": cost_change_pct,
                    "demand_elasticity": elasticity,
                },
                "baseline": {
                    "projected_units": round(base_units, 1),
                    "projected_revenue": round(base_rev, 2),
                    "projected_cogs": round(base_cogs, 2),
                    "projected_gross_profit": round(base_gp, 2),
                    "gross_margin_percent": round((base_gp / base_rev) * 100, 2) if base_rev > 0 else 0.0,
                },
                "scenario": {
                    "projected_units": round(scen_units, 1),
                    "projected_revenue": round(scen_rev, 2),
                    "projected_cogs": round(scen_cogs, 2),
                    "projected_gross_profit": round(scen_gp, 2),
                    "gross_margin_percent": round((scen_gp / scen_rev) * 100, 2) if scen_rev > 0 else 0.0,
                },
                "delta": {
                    "units": round(scen_units - base_units, 1),
                    "revenue": round(scen_rev - base_rev, 2),
                    "gross_profit": round(scen_gp - base_gp, 2),
                },
                "top_impacts": sorted(item_breakdown, key=lambda x: abs(x["scenario_gross_profit"] - x["baseline_gross_profit"]), reverse=True)[:10],
            }
        )
