"""Smart inventory recommendation and reorder simulation engine."""

from __future__ import annotations

import math
from datetime import timedelta
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.forecasting.models import ForecastResult, HistoricalSale, MLModelVersion
from apps.products.models import Product
from apps.sales.models import SaleItem
from apps.suppliers.models import PurchaseOrder, PurchaseOrderItem
from .models import InventoryRecommendation


def compute_product_recommendations(
    store,
    *,
    coverage_days: int = 14,
    safety_factor: float = 0.5,
    lead_time_override: int | None = None,
    persist: bool = True,
) -> list[dict]:
    """
    Calculate Reorder Point, Safety Stock, Target Stock, and Suggested Reorder Quantity
    using forecasted demand (when trained), live sales velocity, supplier lead time,
    minimum stock, and pending purchase orders.
    """
    products = list(Product.objects.filter(store=store, is_active=True).select_related("category", "supplier"))

    # Pending PO quantities per product
    pending_map = {
        r["product_id"]: int((r["ordered"] or 0) - (r["received"] or 0))
        for r in PurchaseOrderItem.objects.filter(
            purchase_order__store=store,
            purchase_order__status__in=[PurchaseOrder.STATUS_ORDERED, PurchaseOrder.STATUS_PARTIAL],
        )
        .values("product_id")
        .annotate(ordered=Sum("quantity_ordered"), received=Sum("quantity_received"))
    }

    # Historical/live 30d daily sales fallback
    since_dt = timezone.now() - timedelta(days=30)
    live_units = {
        r["product_id"]: int(r["u"] or 0)
        for r in SaleItem.objects.filter(sale__store=store, sale__sold_at__gte=since_dt)
        .values("product_id")
        .annotate(u=Sum("quantity"))
    }
    hist_units = {
        r["external_product_id"]: int(r["u"] or 0)
        for r in HistoricalSale.objects.filter(store=store, sale_date__gte=since_dt.date())
        .values("external_product_id")
        .annotate(u=Sum("quantity_sold"))
    }

    active_model = (
        MLModelVersion.objects.filter(store=store, is_active=True)
        .exclude(algorithm="movement_classifier")
        .first()
    )
    forecast_by_sku: dict[str, list[float]] = {}
    if active_model:
        for fr in ForecastResult.objects.filter(store=store, model_version=active_model).order_by("horizon_days"):
            forecast_by_sku.setdefault(fr.product_key, []).append(float(fr.predicted_quantity))

    recommendations_data = []
    model_rows = []

    for p in products:
        lead_time = lead_time_override if lead_time_override is not None else (
            p.supplier.default_lead_time_days if p.supplier else 5
        )
        lead_time = max(1, lead_time)

        units_30d = live_units.get(p.id) or hist_units.get(p.sku) or 0
        avg_daily_hist = units_30d / 30.0

        sku_forecasts = forecast_by_sku.get(p.sku, [])
        if sku_forecasts:
            lead_slice = sku_forecasts[:lead_time]
            lead_demand = sum(lead_slice) if len(lead_slice) == lead_time else (sum(sku_forecasts) / len(sku_forecasts)) * lead_time
            avg_daily = sum(sku_forecasts[:14]) / max(1, min(14, len(sku_forecasts)))
            demand_source = "ML demand forecast"
        else:
            avg_daily = avg_daily_hist
            lead_demand = avg_daily * lead_time
            demand_source = "30-day average sales"

        safety_stock = max(float(p.minimum_stock), round(lead_demand * safety_factor, 2))
        reorder_point = round(lead_demand + safety_stock, 2)
        target_stock = max(float(p.minimum_stock), round(reorder_point + (avg_daily * coverage_days), 2))
        pending_qty = max(0, pending_map.get(p.id, 0))

        # Core formula: Suggested Reorder Quantity = Target Stock - Available Stock - Pending Purchase Quantity (never negative)
        raw_reorder = target_stock - float(p.current_stock) - float(pending_qty)
        suggested_qty = max(0, int(math.ceil(raw_reorder)))

        # Velocity & profitability classification
        if units_30d == 0 and avg_daily < 0.05:
            movement = "non_moving"
        elif avg_daily < 1.5:
            movement = "slow_moving"
        elif avg_daily < 5.0:
            movement = "moderate_moving"
        else:
            movement = "fast_moving"

        profit_class = "low_profit" if p.gross_margin_percent < 20.0 else "high_profit"

        # Explainable status assignment
        days_of_supply = (p.current_stock / avg_daily) if avg_daily > 0.05 else 999.0
        if p.current_stock <= 0 or (avg_daily > 0.1 and p.current_stock < lead_demand):
            rec_status = InventoryRecommendation.STATUS_STOCKOUT
            explanation = (
                f"Potential stockout: {p.current_stock} units on hand covers {days_of_supply:.1f} days, "
                f"below {lead_time}-day lead-time demand ({lead_demand:.1f} units via {demand_source}). "
                f"Reorder {suggested_qty} units (after {pending_qty} pending)."
            )
        elif (p.current_stock + pending_qty) <= reorder_point and suggested_qty > 0:
            rec_status = InventoryRecommendation.STATUS_REORDER_NOW
            explanation = (
                f"Reorder triggered: available ({p.current_stock}) + pending ({pending_qty}) is at or below "
                f"reorder point ({reorder_point:.1f} = {lead_demand:.1f} lead demand + {safety_stock:.1f} safety stock). "
                f"Suggest ordering {suggested_qty} units to reach {target_stock:.0f}-unit target."
            )
        elif p.maximum_stock > 0 and p.current_stock > p.maximum_stock:
            rec_status = InventoryRecommendation.STATUS_EXCESS
            suggested_qty = 0
            explanation = (
                f"Excess inventory: {p.current_stock} units exceeds maximum stock ({p.maximum_stock}) "
                f"with ~{days_of_supply:.0f} days of supply at {avg_daily:.2f}/day. Pause replenishment."
            )
        elif movement in ("slow_moving", "non_moving") and p.current_stock > p.minimum_stock * 2:
            rec_status = InventoryRecommendation.STATUS_SLOW_MOVING
            suggested_qty = 0
            explanation = (
                f"Slow-moving stock: averaging {avg_daily:.2f} units/day with {p.current_stock} units held "
                f"(~{min(999, days_of_supply):.0f} days supply). Avoid adding new purchase volume."
            )
        elif days_of_supply > coverage_days * 2.5 and pending_qty > 0:
            rec_status = InventoryRecommendation.STATUS_REDUCE_PURCHASING
            suggested_qty = 0
            explanation = (
                f"Reduce future purchasing: {p.current_stock} on hand plus {pending_qty} pending covers "
                f"over {days_of_supply:.0f} days of projected demand."
            )
        else:
            rec_status = InventoryRecommendation.STATUS_MAINTAIN
            suggested_qty = 0
            explanation = (
                f"Healthy stock buffer: {p.current_stock} units covers ~{min(999, days_of_supply):.1f} days "
                f"against reorder point {reorder_point:.1f}."
            )

        item_dict = {
            "product_id": p.id,
            "sku": p.sku,
            "product_name": p.name,
            "category": p.category.name,
            "supplier_id": p.supplier_id,
            "supplier_name": p.supplier.name if p.supplier else None,
            "unit_cost": float(p.purchase_price),
            "status": rec_status,
            "current_stock": p.current_stock,
            "pending_purchase_qty": pending_qty,
            "avg_daily_sales": round(avg_daily, 2),
            "forecasted_lead_time_demand": round(lead_demand, 2),
            "safety_stock": round(safety_stock, 2),
            "reorder_point": round(reorder_point, 2),
            "target_stock": round(target_stock, 2),
            "suggested_reorder_qty": suggested_qty,
            "estimated_reorder_cost": round(suggested_qty * float(p.purchase_price), 2),
            "lead_time_days": lead_time,
            "explanation": explanation,
            "movement_class": movement,
            "profitability_class": profit_class,
        }
        recommendations_data.append(item_dict)

        if persist:
            model_rows.append(
                InventoryRecommendation(
                    store=store,
                    product=p,
                    status=rec_status,
                    current_stock=p.current_stock,
                    pending_purchase_qty=pending_qty,
                    avg_daily_sales=round(avg_daily, 2),
                    forecasted_lead_time_demand=round(lead_demand, 2),
                    safety_stock=round(safety_stock, 2),
                    reorder_point=round(reorder_point, 2),
                    target_stock=round(target_stock, 2),
                    suggested_reorder_qty=suggested_qty,
                    lead_time_days=lead_time,
                    explanation=explanation,
                    movement_class=movement,
                    profitability_class=profit_class,
                )
            )

    if persist:
        with transaction.atomic():
            InventoryRecommendation.objects.filter(store=store).delete()
            InventoryRecommendation.objects.bulk_create(model_rows, batch_size=200)

    recommendations_data.sort(key=lambda r: (-r["suggested_reorder_qty"], r["current_stock"]))
    return recommendations_data
