"""Forecasting accuracy metrics and residual uncertainty interval estimators."""

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def compute_regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, R2, and WAPE (Weighted Absolute Percentage Error)."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(0.0, np.asarray(y_pred, dtype=float))

    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 and np.var(y_true) > 1e-9 else 0.0
    total_actual = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(np.abs(y_true - y_pred)) / total_actual * 100.0) if total_actual > 0 else 0.0

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2_score": round(r2, 4),
        "wape": round(wape, 2),
    }


def estimate_residual_interval_params(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """
    Compute empirical out-of-sample residual quantiles (10th and 90th percentile)
    to construct statistically grounded 80% prediction intervals without fabricating confidence scores.
    """
    residuals = np.asarray(y_true, dtype=float) - np.maximum(0.0, np.asarray(y_pred, dtype=float))
    if len(residuals) == 0:
        return {"residual_q10": 0.0, "residual_q90": 0.0, "residual_std": 0.0}
    return {
        "residual_q10": round(float(np.percentile(residuals, 10)), 4),
        "residual_q90": round(float(np.percentile(residuals, 90)), 4),
        "residual_std": round(float(np.std(residuals)), 4),
    }
