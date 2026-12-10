"""Dataset validation, column mapping, missing-value handling, and deduplication."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any
import numpy as np
import pandas as pd


STANDARD_COLUMNS = [
    "date",
    "product_id",
    "product_name",
    "category",
    "quantity_sold",
    "unit_selling_price",
    "unit_purchase_price",
    "discount",
    "store_id",
    "is_promotion",
    "is_holiday",
]

DEFAULT_COLUMN_ALIASES = {
    "date": ["date", "sale_date", "order_date", "transaction_date", "day"],
    "product_id": ["product_id", "sku", "item_id", "product_code"],
    "product_name": ["product_name", "name", "item_name", "title"],
    "category": ["category", "category_name", "department"],
    "quantity_sold": ["quantity_sold", "quantity", "qty", "units_sold", "units"],
    "unit_selling_price": ["unit_selling_price", "selling_price", "price", "unit_price"],
    "unit_purchase_price": ["unit_purchase_price", "purchase_price", "cost", "unit_cost"],
    "discount": ["discount", "discount_amount"],
    "store_id": ["store_id", "store", "store_code"],
    "is_promotion": ["is_promotion", "promo", "promotion"],
    "is_holiday": ["is_holiday", "holiday"],
}


def auto_detect_column_mapping(columns: list[str]) -> dict[str, str]:
    """Infer mapping from uploaded CSV column names to RetailMind canonical fields."""
    lowered = {c.strip().lower(): c for c in columns}
    mapping: dict[str, str] = {}
    for canonical, aliases in DEFAULT_COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lowered:
                mapping[canonical] = lowered[alias]
                break
    return mapping


@dataclass
class ValidationSummary:
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    missing_values: dict[str, int] = field(default_factory=dict)
    invalid_records: list[dict[str, Any]] = field(default_factory=list)
    preview_rows: list[dict[str, Any]] = field(default_factory=list)


def validate_and_clean_sales_df(
    raw_df: pd.DataFrame,
    column_mapping: dict[str, str] | None = None,
) -> tuple[pd.DataFrame, ValidationSummary]:
    """
    Validate, clean, and normalize raw retail sales CSV data.
    Returns cleaned DataFrame and structured ValidationSummary.
    """
    total_rows = len(raw_df)
    if total_rows == 0:
        return pd.DataFrame(), ValidationSummary(0, 0, 0, 0)

    mapping = column_mapping or auto_detect_column_mapping(list(raw_df.columns))
    df = pd.DataFrame()
    for canonical in STANDARD_COLUMNS:
        src = mapping.get(canonical)
        if src and src in raw_df.columns:
            df[canonical] = raw_df[src]
        else:
            df[canonical] = np.nan

    missing_values = {col: int(df[col].isna().sum()) for col in ["date", "product_id", "product_name", "category", "quantity_sold", "unit_selling_price"]}

    # Fill optional numeric/bool fields safely
    df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0.0).clip(lower=0.0)
    df["category"] = df["category"].where(df["category"].notna(), "General").astype(str).str.strip().replace("", "General")
    df["store_id"] = df["store_id"].where(df["store_id"].notna(), "DEFAULT").astype(str).str.strip()
    df["is_promotion"] = df["is_promotion"].fillna(0).astype(str).str.lower().isin(["1", "true", "yes"])
    df["is_holiday"] = df["is_holiday"].fillna(0).astype(str).str.lower().isin(["1", "true", "yes"])

    invalid_records: list[dict[str, Any]] = []
    valid_indices: list[int] = []

    parsed_dates = pd.to_datetime(df["date"], errors="coerce")
    qty_num = pd.to_numeric(df["quantity_sold"], errors="coerce")
    sell_num = pd.to_numeric(df["unit_selling_price"], errors="coerce")
    cost_num = pd.to_numeric(df["unit_purchase_price"], errors="coerce")

    for idx in range(total_rows):
        reasons = []
        if pd.isna(parsed_dates.iloc[idx]):
            reasons.append("Invalid or missing date")
        pid = str(df["product_id"].iloc[idx]).strip() if pd.notna(df["product_id"].iloc[idx]) else ""
        pname = str(df["product_name"].iloc[idx]).strip() if pd.notna(df["product_name"].iloc[idx]) else ""
        if not pid:
            reasons.append("Missing product_id")
        if not pname:
            reasons.append("Missing product_name")
        q = qty_num.iloc[idx]
        if pd.isna(q) or q < 0:
            reasons.append("Invalid negative or missing quantity_sold")
        sp = sell_num.iloc[idx]
        if pd.isna(sp) or sp <= 0:
            reasons.append("Invalid unit_selling_price (must be > 0)")

        if reasons:
            if len(invalid_records) < 50:
                invalid_records.append({"row": idx + 2, "product_id": pid, "reasons": reasons})
        else:
            valid_indices.append(idx)

    clean = df.iloc[valid_indices].copy()
    if clean.empty:
        return clean, ValidationSummary(
            total_rows=total_rows,
            valid_rows=0,
            invalid_rows=total_rows,
            duplicate_rows=0,
            missing_values=missing_values,
            invalid_records=invalid_records,
            preview_rows=[],
        )

    clean["date"] = parsed_dates.iloc[valid_indices].dt.date
    clean["product_id"] = clean["product_id"].astype(str).str.strip()
    clean["product_name"] = clean["product_name"].astype(str).str.strip()
    clean["quantity_sold"] = qty_num.iloc[valid_indices].round().astype(int)
    clean["unit_selling_price"] = sell_num.iloc[valid_indices].round(2)

    # Impute missing purchase price at 68% of selling price (flagged/cleanly handled)
    cost_valid = cost_num.iloc[valid_indices]
    clean["unit_purchase_price"] = np.where(
        cost_valid.notna() & (cost_valid >= 0),
        cost_valid,
        (clean["unit_selling_price"] * 0.68).round(2),
    )

    # Duplicate detection on (store_id, date, product_id, quantity_sold, unit_selling_price)
    clean["record_hash"] = clean.apply(
        lambda r: hashlib.sha256(
            f"{r['store_id']}|{r['date']}|{r['product_id']}|{r['quantity_sold']}|{r['unit_selling_price']}".encode()
        ).hexdigest(),
        axis=1,
    )
    before_dedup = len(clean)
    clean = clean.drop_duplicates(subset=["record_hash"]).reset_index(drop=True)
    duplicate_rows = before_dedup - len(clean)

    preview_df = clean.head(10).copy()
    preview_df["date"] = preview_df["date"].astype(str)
    preview_rows = preview_df.drop(columns=["record_hash"]).to_dict(orient="records")

    summary = ValidationSummary(
        total_rows=total_rows,
        valid_rows=len(clean),
        invalid_rows=total_rows - before_dedup,
        duplicate_rows=duplicate_rows,
        missing_values=missing_values,
        invalid_records=invalid_records,
        preview_rows=preview_rows,
    )
    return clean, summary


def prepare_daily_product_panel(records_df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate transactional sales into a continuous daily panel per SKU with zero-fill
    on inactive days so lag and rolling features represent true calendar demand.
    """
    if records_df.empty:
        return pd.DataFrame()

    df = records_df.copy()
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    agg = (
        df.groupby(["product_key", "product_name", "category_name", "sale_date"], as_index=False)
        .agg(
            quantity_sold=("quantity_sold", "sum"),
            unit_selling_price=("unit_selling_price", "mean"),
            unit_purchase_price=("unit_purchase_price", "mean"),
            discount_amount=("discount_amount", "sum"),
            is_promotion=("is_promotion", "max"),
            is_holiday=("is_holiday", "max"),
        )
    )

    min_date = agg["sale_date"].min()
    max_date = agg["sale_date"].max()
    full_dates = pd.date_range(min_date, max_date, freq="D")

    panels = []
    for pkey, grp in agg.groupby("product_key"):
        grp = grp.sort_values("sale_date").set_index("sale_date").reindex(full_dates)
        grp.index.name = "sale_date"
        grp["product_key"] = pkey
        grp["product_name"] = grp["product_name"].ffill().bfill()
        grp["category_name"] = grp["category_name"].ffill().bfill()
        grp["unit_selling_price"] = grp["unit_selling_price"].ffill().bfill()
        grp["unit_purchase_price"] = grp["unit_purchase_price"].ffill().bfill()
        grp["quantity_sold"] = grp["quantity_sold"].fillna(0.0)
        grp["discount_amount"] = grp["discount_amount"].fillna(0.0)
        grp["is_promotion"] = grp["is_promotion"].fillna(False).astype(int)
        grp["is_holiday"] = grp["is_holiday"].fillna(False).astype(int)
        panels.append(grp.reset_index())

    return pd.concat(panels, ignore_index=True).sort_values(["product_key", "sale_date"]).reset_index(drop=True)
