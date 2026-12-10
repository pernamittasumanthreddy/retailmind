"""Time-aware training, hyperparameter tuning, model comparison, and Joblib persistence."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml_engine.evaluation.metrics import compute_regression_metrics, estimate_residual_interval_params
from ml_engine.feature_engineering.features import REGRESSION_NUMERIC_FEATURES, engineer_demand_features
from ml_engine.preprocessing.cleaner import prepare_daily_product_panel


@dataclass
class TrainedModelResult:
    algorithm: str
    model_name: str
    artifact_path: str
    metrics: dict[str, float]
    residual_params: dict[str, float]
    hyperparameters: dict[str, Any]
    training_rows: int
    test_rows: int
    validation_actual_vs_pred: list[dict[str, Any]]
    is_best: bool = False


def _build_preprocessor(scale_numeric: bool = False) -> ColumnTransformer:
    num_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        num_steps.append(("scaler", StandardScaler()))
    return ColumnTransformer(
        transformers=[
            ("num", Pipeline(num_steps), REGRESSION_NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["category_name"]),
        ],
        remainder="drop",
    )


def train_and_evaluate_models(
    records_df: pd.DataFrame,
    artifacts_dir: Path,
    store_tag: str = "global",
) -> tuple[list[TrainedModelResult], dict[str, Any] | None]:
    """
    Train Linear Regression, Random Forest, Gradient Boosting, and HistGradientBoosting
    using a strict chronological (time-aware) train/test split and TimeSeriesSplit CV tuning.
    Also trains a RandomForestClassifier for SKU movement velocity classification.
    """
    panel = prepare_daily_product_panel(records_df)
    if panel.empty or len(panel) < 30:
        raise ValueError("At least 30 daily product-date observations are required to train forecasting models.")

    featured = engineer_demand_features(panel)
    featured = featured.sort_values("sale_date").reset_index(drop=True)

    # Strict time-aware split: first 80% of calendar dates -> train, last 20% -> out-of-time test
    unique_dates = sorted(featured["sale_date"].unique())
    if len(unique_dates) < 10:
        raise ValueError("At least 10 distinct calendar days are required for a time-aware train/test split.")

    split_idx = max(7, int(len(unique_dates) * 0.8))
    if split_idx >= len(unique_dates):
        split_idx = len(unique_dates) - 2
    cutoff_date = unique_dates[split_idx]

    train_df = featured[featured["sale_date"] < cutoff_date].copy()
    test_df = featured[featured["sale_date"] >= cutoff_date].copy()

    feature_cols = REGRESSION_NUMERIC_FEATURES + ["category_name"]
    X_train = train_df[feature_cols]
    y_train = train_df["quantity_sold"].values
    X_test = test_df[feature_cols]
    y_test = test_df["quantity_sold"].values

    n_splits = min(3, max(2, len(unique_dates[:split_idx]) // 5))
    tscv = TimeSeriesSplit(n_splits=n_splits)

    candidates = [
        (
            "linear_regression",
            "Linear Regression Baseline",
            Pipeline([("prep", _build_preprocessor(scale_numeric=True)), ("est", LinearRegression())]),
            {},
        ),
        (
            "random_forest",
            "Random Forest Regressor",
            Pipeline([("prep", _build_preprocessor()), ("est", RandomForestRegressor(random_state=42, n_jobs=-1))]),
            {"est__n_estimators": [60, 120], "est__max_depth": [8, 14]},
        ),
        (
            "gradient_boosting",
            "Gradient Boosting Regressor",
            Pipeline([("prep", _build_preprocessor()), ("est", GradientBoostingRegressor(random_state=42))]),
            {"est__n_estimators": [80, 140], "est__learning_rate": [0.05, 0.1], "est__max_depth": [3, 4]},
        ),
        (
            "hist_gradient_boosting",
            "HistGradientBoosting Regressor",
            Pipeline([("prep", _build_preprocessor()), ("est", HistGradientBoostingRegressor(random_state=42))]),
            {"est__max_iter": [80, 150], "est__learning_rate": [0.05, 0.1], "est__max_depth": [4, 7]},
        ),
    ]

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    results: list[TrainedModelResult] = []

    for algo_code, model_name, pipeline, param_grid in candidates:
        if param_grid and len(X_train) >= 24:
            search = GridSearchCV(
                pipeline,
                param_grid=param_grid,
                cv=tscv,
                scoring="neg_mean_absolute_error",
                n_jobs=1,
            )
            search.fit(X_train, y_train)
            best_est = search.best_estimator_
            best_params = {k.replace("est__", ""): v for k, v in search.best_params_.items()}
        else:
            best_est = pipeline.fit(X_train, y_train)
            best_params = {}

        preds = np.maximum(0.0, best_est.predict(X_test))
        metrics = compute_regression_metrics(y_test, preds)
        residual_params = estimate_residual_interval_params(y_test, preds)

        # Build test-period actual vs predicted aggregate comparison by date
        eval_frame = test_df[["sale_date", "product_key", "product_name"]].copy()
        eval_frame["actual"] = y_test
        eval_frame["predicted"] = np.round(preds, 2)
        daily_comp = (
            eval_frame.groupby("sale_date", as_index=False)[["actual", "predicted"]]
            .sum()
            .sort_values("sale_date")
        )
        validation_series = [
            {
                "date": pd.to_datetime(r["sale_date"]).strftime("%Y-%m-%d"),
                "actual": round(float(r["actual"]), 2),
                "predicted": round(float(r["predicted"]), 2),
            }
            for _, r in daily_comp.iterrows()
        ]

        artifact_file = artifacts_dir / f"{store_tag}_{algo_code}_{stamp}.joblib"
        payload = {
            "pipeline": best_est,
            "algorithm": algo_code,
            "feature_columns": feature_cols,
            "residual_params": residual_params,
            "metrics": metrics,
            "trained_at": stamp,
        }
        joblib.dump(payload, artifact_file)

        results.append(
            TrainedModelResult(
                algorithm=algo_code,
                model_name=model_name,
                artifact_path=str(artifact_file),
                metrics=metrics,
                residual_params=residual_params,
                hyperparameters=best_params,
                training_rows=len(train_df),
                test_rows=len(test_df),
                validation_actual_vs_pred=validation_series,
            )
        )

    # Mark lowest RMSE (tie-break MAE) as best forecasting model
    best_result = min(results, key=lambda r: (r.metrics["rmse"], r.metrics["mae"]))
    best_result.is_best = True

    # Train RandomForestClassifier for product movement velocity classification
    classifier_meta = _train_movement_classifier(featured, artifacts_dir, store_tag, stamp)
    return results, classifier_meta


def _train_movement_classifier(
    featured_df: pd.DataFrame,
    artifacts_dir: Path,
    store_tag: str,
    stamp: str,
) -> dict[str, Any] | None:
    """Train a RandomForestClassifier on product-level demand velocity & margin stats."""
    sku_stats = (
        featured_df.groupby(["product_key", "category_name"], as_index=False)
        .agg(
            avg_daily_qty=("quantity_sold", "mean"),
            std_daily_qty=("quantity_sold", "std"),
            total_qty=("quantity_sold", "sum"),
            avg_price=("unit_selling_price", "mean"),
            avg_cost=("unit_purchase_price", "mean"),
            promo_ratio=("is_promotion", "mean"),
        )
        .fillna(0.0)
    )
    if len(sku_stats) < 6:
        return None

    sku_stats["margin_pct"] = np.where(
        sku_stats["avg_price"] > 0,
        (sku_stats["avg_price"] - sku_stats["avg_cost"]) / sku_stats["avg_price"] * 100.0,
        0.0,
    )

    def _label_movement(avg_q: float) -> str:
        if avg_q <= 0.05:
            return "non_moving"
        if avg_q < 1.5:
            return "slow_moving"
        if avg_q < 5.0:
            return "moderate_moving"
        return "fast_moving"

    sku_stats["movement_label"] = sku_stats["avg_daily_qty"].apply(_label_movement)
    if sku_stats["movement_label"].nunique() < 2:
        return None

    clf_features = ["avg_daily_qty", "std_daily_qty", "avg_price", "margin_pct", "promo_ratio"]
    X = sku_stats[clf_features]
    y = sku_stats["movement_label"]

    clf = RandomForestClassifier(n_estimators=80, max_depth=6, random_state=42)
    clf.fit(X, y)
    acc = float(accuracy_score(y, clf.predict(X)))

    clf_path = artifacts_dir / f"{store_tag}_movement_classifier_{stamp}.joblib"
    joblib.dump({"classifier": clf, "features": clf_features}, clf_path)
    return {
        "algorithm": "movement_classifier",
        "model_name": "Random Forest Movement Classifier",
        "artifact_path": str(clf_path),
        "accuracy": round(acc, 4),
        "training_rows": len(sku_stats),
    }
