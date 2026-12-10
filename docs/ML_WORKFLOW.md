# RetailMind Local Machine Learning Workflow

## 1. Data Ingestion & Preprocessing (`ml_engine/preprocessing/cleaner.py`)

- Validates CSV uploads against canonical columns (`date`, `product_id`, `product_name`, `category`, `quantity_sold`, `unit_selling_price`, `unit_purchase_price`, `discount`, `is_promotion`, `is_holiday`).
- Auto-detects column aliases and supports interactive column remapping.
- Rejects negative quantities, invalid dates, and non-positive prices while capturing row-level diagnostics.
- Computes SHA-256 record hashes to eliminate duplicate historical records.
- Builds a continuous daily panel per SKU with calendar zero-filling so inactive days are accurately represented.

## 2. Feature Engineering (`ml_engine/feature_engineering/features.py`)

All lag and rolling features are shifted by at least 1 day to eliminate target leakage:

- **Calendar & Cyclical**: `day_of_week`, `is_weekend`, `month`, `week_of_year`, `day_of_year`, `month_sin`, `month_cos`, `dow_sin`, `dow_cos`
- **Pricing & Events**: `unit_selling_price`, `unit_purchase_price`, `discount_rate`, `is_promotion`, `is_holiday`
- **Autoregressive & Rolling**: `lag_1`, `lag_7`, `lag_14`, `rolling_mean_7`, `rolling_mean_14`, `rolling_mean_30`, `rolling_std_7`
- **Categorical**: One-hot encoded `category_name` (`handle_unknown="ignore"`).

## 3. Chronological Training & Tuning (`ml_engine/training/trainer.py`)

- **Split**: First 80% of chronological dates form the training window; the final 20% form the out-of-time test window.
- **Cross-Validation**: `TimeSeriesSplit` inside `GridSearchCV` optimizes hyperparameters without shuffling time order.
- **Models Evaluated**:
  1. `LinearRegression` (standardized numeric baseline)
  2. `RandomForestRegressor`
  3. `GradientBoostingRegressor`
  4. `HistGradientBoostingRegressor`
- **Movement Classifier**: `RandomForestClassifier` trained on product velocity, price, margin %, and promotion ratio (`fast_moving`, `moderate_moving`, `slow_moving`, `non_moving`).
- **Persistence**: Every trained model pipeline and metadata bundle is saved locally using `joblib.dump` inside `backend/ml_artifacts/`.

## 4. Evaluation & Residual Uncertainty (`ml_engine/evaluation/metrics.py`)

- Metrics reported per model version: **MAE**, **RMSE**, **R²**, and **WAPE**.
- Empirical 10th and 90th percentile out-of-sample residuals (`residual_q10`, `residual_q90`) are stored with each model and scaled gently over multi-day horizons (`sqrt(1 + step/14)`) to form statistically grounded prediction intervals.

## 5. Smart Reorder Math (`apps/recommendations/services.py`)

- `Reorder Point = Expected Lead-Time Demand + Safety Stock`
- `Target Stock = Reorder Point + (Avg Daily Sales × Coverage Days)`
- `Suggested Reorder Quantity = max(0, ceil(Target Stock - Available Stock - Pending Purchase Quantity))`
