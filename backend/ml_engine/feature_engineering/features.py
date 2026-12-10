"""Time-series feature engineering for demand forecasting."""

from __future__ import annotations

import numpy as np
import pandas as pd


REGRESSION_NUMERIC_FEATURES = [
    "unit_selling_price",
    "unit_purchase_price",
    "discount_rate",
    "day_of_week",
    "is_weekend",
    "month",
    "week_of_year",
    "day_of_year",
    "month_sin",
    "month_cos",
    "dow_sin",
    "dow_cos",
    "is_promotion",
    "is_holiday",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_mean_30",
    "rolling_std_7",
]


def engineer_demand_features(panel_df: pd.DataFrame) -> pd.DataFrame:
    """
    Create calendar, seasonal, price/promo, lag, and rolling window demand features
    without future target leakage (all lags/rollings strictly shifted by >= 1 day).
    """
    if panel_df.empty:
        return panel_df

    df = panel_df.sort_values(["product_key", "sale_date"]).copy()
    dt = pd.to_datetime(df["sale_date"])

    df["day_of_week"] = dt.dt.day_of_week
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["month"] = dt.dt.month
    df["week_of_year"] = dt.dt.isocalendar().week.astype(int)
    df["day_of_year"] = dt.dt.day_of_year

    # Cyclical seasonal encodings
    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12.0)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12.0)
    df["dow_sin"] = np.sin(2 * np.pi * df["day_of_week"] / 7.0)
    df["dow_cos"] = np.cos(2 * np.pi * df["day_of_week"] / 7.0)

    denom = (df["unit_selling_price"] * np.maximum(df["quantity_sold"], 1.0)).replace(0, np.nan)
    df["discount_rate"] = (df["discount_amount"] / denom).fillna(0.0).clip(0.0, 0.9)

    grouped = df.groupby("product_key")["quantity_sold"]
    df["lag_1"] = grouped.shift(1)
    df["lag_7"] = grouped.shift(7)
    df["lag_14"] = grouped.shift(14)

    shifted = grouped.shift(1)
    df["rolling_mean_7"] = shifted.groupby(df["product_key"]).transform(lambda s: s.rolling(7, min_periods=1).mean())
    df["rolling_mean_14"] = shifted.groupby(df["product_key"]).transform(lambda s: s.rolling(14, min_periods=1).mean())
    df["rolling_mean_30"] = shifted.groupby(df["product_key"]).transform(lambda s: s.rolling(30, min_periods=1).mean())
    df["rolling_std_7"] = shifted.groupby(df["product_key"]).transform(lambda s: s.rolling(7, min_periods=2).std()).fillna(0.0)

    # Fill early lag warm-up rows with product-level rolling mean or 0
    for col in ["lag_1", "lag_7", "lag_14", "rolling_mean_7", "rolling_mean_14", "rolling_mean_30"]:
        df[col] = df[col].fillna(0.0)

    return df
