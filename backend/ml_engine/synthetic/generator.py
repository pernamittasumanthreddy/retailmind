"""Realistic synthetic retail sales dataset generator for demo & testing."""

from __future__ import annotations

from datetime import date, timedelta
import numpy as np
import pandas as pd


SYNTHETIC_CATALOG = [
    ("GRC-101", "Organic Extra Virgin Olive Oil 750ml", "Pantry & Oils", "Verona Grove", 8.40, 15.99, 6.5, "fast"),
    ("GRC-102", "Artisan Sourdough Loaf", "Bakery", "Hearth & Crumb", 1.95, 5.49, 14.0, "fast"),
    ("GRC-103", "Single-Origin Arabica Beans 500g", "Beverages", "Roastcraft", 7.20, 14.50, 5.8, "fast"),
    ("GRC-104", "Grass-Fed Whole Milk 1L", "Dairy & Refrigerated", "Meadowvale", 1.60, 3.29, 18.0, "fast"),
    ("GRC-105", "Aged Parmigiano Reggiano 250g", "Dairy & Refrigerated", "Caseificio", 5.80, 11.99, 3.4, "moderate"),
    ("GRC-106", "Wildflower Raw Honey 350g", "Pantry & Oils", "Apiary Co.", 4.90, 9.75, 2.8, "moderate"),
    ("GRC-107", "Cold-Pressed Valencia Orange Juice 1L", "Beverages", "Sunorchard", 2.30, 4.99, 8.2, "fast"),
    ("GRC-108", "Truffle Risotto Rice 500g", "Pantry & Oils", "Piedmont Mills", 4.10, 7.80, 1.1, "slow"),
    ("GRC-109", "Sparkling Mineral Water 6-Pack", "Beverages", "Alpine Spring", 2.80, 6.49, 9.5, "fast"),
    ("GRC-110", "Sea Salt Dark Chocolate 72%", "Snacks & Confectionery", "Cacao Craft", 1.75, 4.25, 6.2, "fast"),
    ("GRC-111", "Heirloom Cherry Tomatoes 400g", "Fresh Produce", "Greenhouse Farms", 1.85, 3.99, 11.5, "fast"),
    ("GRC-112", "Hass Avocados (4-Pack)", "Fresh Produce", "Greenhouse Farms", 2.60, 5.49, 10.2, "fast"),
    ("GRC-113", "Smoked Paprika Rub 120g", "Spices & Condiments", "Ember Spice", 2.20, 4.95, 0.8, "slow"),
    ("GRC-114", "Aged Balsamic Vinegar 250ml", "Pantry & Oils", "Modena Gold", 6.50, 13.50, 2.1, "moderate"),
    ("GRC-115", "Greek Strained Yogurt 500g", "Dairy & Refrigerated", "Olympus Dairy", 2.05, 4.49, 9.0, "fast"),
    ("GRC-116", "Organic Almond Butter 340g", "Pantry & Oils", "NutriMill", 5.40, 10.49, 2.9, "moderate"),
    ("GRC-117", "Matcha Ceremonial Tin 50g", "Beverages", "Kyoto Leaf", 11.20, 19.99, 0.6, "slow"),
    ("GRC-118", "Rosemary Olive Oil Crackers", "Snacks & Confectionery", "Hearth & Crumb", 1.55, 3.89, 5.4, "moderate"),
]


def generate_synthetic_retail_sales(
    days: int = 120,
    end_date: date | None = None,
    store_code: str = "RM-MAIN",
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate realistic synthetic daily retail sales records with weekend peaks,
    seasonal sine waves, holiday surges, and promotional discounts.
    """
    rng = np.random.default_rng(seed)
    end = end_date or date.today()
    start = end - timedelta(days=days - 1)

    rows = []
    for day_offset in range(days):
        cur_date = start + timedelta(days=day_offset)
        dow = cur_date.weekday()
        day_of_year = cur_date.timetuple().tm_yday

        weekend_factor = 1.28 if dow in (4, 5, 6) else 0.94
        seasonal_factor = 1.0 + 0.16 * np.sin(2 * np.pi * day_of_year / 365.0)
        is_holiday = int((cur_date.month == 12 and cur_date.day in (23, 24, 31)) or (cur_date.month == 11 and cur_date.day in (24, 25, 26)))
        holiday_factor = 1.38 if is_holiday else 1.0

        for sku, name, category, brand, cost, price, base_lambda, tier in SYNTHETIC_CATALOG:
            is_promo = int(rng.random() < 0.08)
            promo_factor = 1.35 if is_promo else 1.0
            cat_season = 1.12 if (category == "Beverages" and cur_date.month in (5, 6, 7, 8)) else 1.0
            lam = max(0.05, base_lambda * weekend_factor * seasonal_factor * holiday_factor * promo_factor * cat_season)
            qty = int(rng.poisson(lam))
            if qty == 0 and tier != "slow":
                qty = 1 if rng.random() < 0.4 else 0
            if qty <= 0:
                continue

            discount = round(qty * price * 0.10, 2) if is_promo else 0.0
            rows.append(
                {
                    "date": cur_date.isoformat(),
                    "product_id": sku,
                    "product_name": name,
                    "category": category,
                    "brand": brand,
                    "quantity_sold": qty,
                    "unit_selling_price": price,
                    "unit_purchase_price": cost,
                    "discount": discount,
                    "store_id": store_code,
                    "is_promotion": is_promo,
                    "is_holiday": is_holiday,
                    "is_synthetic": True,
                }
            )

    return pd.DataFrame(rows)
