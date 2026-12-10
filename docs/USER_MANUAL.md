# RetailMind User Manual

## Getting Started

1. **Sign In or Register**: Visit `/register` to create a new store account, or visit `/login?demo=1` to explore the seeded **Verdant Market** stores with any of the 4 RBAC roles.
2. **Switch Active Store**: Use the store dropdown in the top application header to switch between assigned retail locations. Every dashboard, ledger, forecast, and export updates to the selected store.

## Core Operational Workflows

### Business Overview (`/app`)
- Switch between `Today`, `Last 7d`, `Last 30d`, `Last 90d`, or `Custom` date windows.
- Review Revenue, Gross Profit, Margin %, Inventory Valuation, Low-Stock/Out-of-Stock counts, and Multi-Store Comparison.

### Products & Catalog (`/app/products`)
- Search by SKU/name/brand, filter by category or stock health, and sort by price or stock.
- Use **Add Product**, **Bulk Edit** (via row checkboxes), **Import CSV**, **Export CSV**, or the **History** icon on any SKU.

### Sales & Invoices (`/app/sales`)
- Click **New Sale Order** to add multiple SKUs, apply discounts, select payment method, and deduct inventory atomically.
- Click **View** on any order to inspect line-item COGS/profit or **Download PDF Invoice**.

### Inventory Ledger (`/app/inventory`)
- Record **Stock In**, **Stock Out**, **Manual Adjustments**, or **Physical Cycle Count Reconciliations**.
- Every movement creates an immutable entry in the Permanent Inventory Movement Ledger.

### CSV Datasets (`/app/datasets`)
- Upload historical sales CSVs (e.g. `datasets/demo_retail_sales.csv`), inspect auto-detected column mappings, review missing/duplicate/invalid rows, and click **Confirm & Import Rows**.
- Or click **Generate Synthetic Demo (120d)** to populate realistic seasonal test data clearly badged `Synthetic Demo`.

### Demand Forecasting (`/app/forecasting`)
- Click **Train All 4 Models** to run chronological Scikit-learn training and view MAE, RMSE, R², and WAPE side-by-side.
- Toggle **Next 7 Days** vs **Next 30 Days**, filter by product or category, and inspect weekday seasonality.

### Profit Intelligence & What-If Lab (`/app/profit`)
- Inspect realized revenue, COGS, gross profit, margin tiers, and velocity classifications.
- Adjust the **What-If Price & Discount Simulator** sliders to compare baseline vs. scenario profit without modifying store records.

### Reorder Planner (`/app/recommendations`)
- Review explainable reorder alerts (`Reorder Now`, `Stockout Warning`, `Excess Inventory`, `Slow-Moving`, `Maintain`) and test coverage/lead-time parameters in the **Reorder Policy Simulator**.

### Reports & Exports (`/app/reports`)
- Preview and download all 8 operational reports in **CSV**, **Excel (.xlsx)**, or **PDF** format.
