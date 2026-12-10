"""Recursive multi-step demand forecasting using persisted Joblib pipelines."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any
import joblib
import numpy as np
import pandas as pd

from ml_engine.feature_engineering.features import REGRESSION_NUMERIC_FEATURES
from ml_engine.preprocessing.cleaner import prepare_daily_product_panel


def generate_multi_horizon_forecasts(
    artifact_path: str,
    records_df: pd.DataFrame,
    horizon_days: int = 30,
    start_date: date | None = None,
) -> list[dict[str, Any]]:
    """
    Load a persisted Joblib regression model and iteratively forecast daily demand
    for each product over `horizon_days` (updating lags/rolling windows recursively).
    Uncertainty intervals are computed strictly from out-of-sample residual quantiles.
    """
    bundle = joblib.load(artifact_path)
    pipeline = bundle["pipeline"]
    residual_params = bundle.get("residual_params", {})
    q10 = float(residual_params.get("residual_q10", -1.0))
    q90 = float(residual_params.get("residual_q90", 1.0))

    panel = prepare_daily_product_panel(records_df)
    if panel.empty:
        return []

    last_hist_date = pd.to_datetime(panel["sale_date"]).max().date()
    forecast_start = start_date or (last_hist_date + timedelta(days=1))

    all_forecasts: list[dict[str, Any]] = []
    feature_cols = REGRESSION_NUMERIC_FEATURES + ["category_name"]

    for pkey, grp in panel.groupby("product_key"):
        grp = grp.sort_values("sale_date")
        history = list(grp["quantity_sold"].astype(float).tail(30).values)
        while len(history) < 14:
            history.insert(0, history[0] if history else 0.0)

        product_name = str(grp["product_name"].iloc[-1])
        category_name = str(grp["category_name"].iloc[-1])
        sell_price = float(grp["unit_selling_price"].iloc[-1])
        cost_price = float(grp["unit_purchase_price"].iloc[-1])

        for step in range(horizon_days):
            f_date = forecast_start + timedelta(days=step)
            dow = f_date.weekday()
            month = f_date.month
            week_of_year = f_date.isocalendar()[1]
            day_of_year = f_date.timetuple().tm_yday

            lag_1 = history[-1]
            lag_7 = history[-7] if len(history) >= 7 else history[0]
            lag_14 = history[-14] if len(history) >= 14 else history[0]
            roll_7 = float(np.mean(history[-7:]))
            roll_14 = float(np.mean(history[-14:]))
            roll_30 = float(np.mean(history[-30:]))
            roll_std_7 = float(np.std(history[-7:], ddof=1)) if len(history[-7:]) > 1 else 0.0

            row = pd.DataFrame(
                [
                    {
                        "unit_selling_price": sell_price,
                        "unit_purchase_price": cost_price,
                        "discount_rate": 0.0,
                        "day_of_week": dow,
                        "is_weekend": int(dow >= 5),
                        "month": month,
                        "week_of_year": week_of_year,
                        "day_of_year": day_of_year,
                        "month_sin": float(np.sin(2 * np.pi * month / 12.0)),
                        "month_cos": float(np.cos(2 * np.pi * month / 12.0)),
                        "dow_sin": float(np.sin(2 * np.pi * dow / 7.0)),
                        "dow_cos": float(np.cos(2 * np.pi * dow / 7.0)),
                        "is_promotion": 0,
                        "is_holiday": 0,
                        "lag_1": lag_1,
                        "lag_7": lag_7,
                        "lag_14": lag_14,
                        "rolling_mean_7": roll_7,
                        "rolling_mean_14": roll_14,
                        "rolling_mean_30": roll_30,
                        "rolling_std_7": roll_std_7,
                        "category_name": category_name,
                    }
                ]
            )[feature_cols]

            pred_qty = max(0.0, float(pipeline.predict(row)[0]))
            # Scale interval gently by sqrt(1 + step/14) for multi-step horizon widening
            scale = float(np.sqrt(1.0 + step / 14.0))
            lower = max(0.0, round(pred_qty + q10 * scale, 2))
            upper = max(pred_qty, round(pred_qty + q90 * scale, 2))

            history.append(pred_qty)
            predicted_rev = round(pred_qty * sell_price, 2)
            predicted_profit = round(pred_qty * (sell_price - cost_price), 2)

            all_forecasts.append(
                {
                    "product_key": pkey,
                    "product_name": product_name,
                    "category_name": category_name,
                    "forecast_date": f_date,
                    "horizon_days": step + 1,
                    "predicted_quantity": round(pred_qty, 2),
                    "lower_bound": lower,
                    "upper_bound": upper,
                    "uncertainty_note": "Empirical 10th-90th out-of-sample residual interval",
                    "predicted_revenue": predicted_rev,
                    "predicted_profit": predicted_profit,
                }
            )

    return all_forecasts
