# RetailMind System Architecture

## High-Level Topology

```
+---------------------------------------------------------------+
|                React + TypeScript SPA (Vite)                  |
|  Landing / Public Pages  |  13 Authenticated Operations Views |
+-----------------------------+---------------------------------+
                              | HTTPS / REST JSON + JWT Bearer
                              | Header: X-Store-ID
+-----------------------------v---------------------------------+
|                Django 5.1 + DRF API Gateway                   |
|  RolePermission + StoreScopedMixin + ScopedRateThrottle       |
+----+------------+-------------+----------------+--------------+
     |            |             |                |
     v            v             v                v
+---------+ +-----------+ +------------+ +----------------------+
| Accounts| | Catalog & | | Sales &    | | Local ML Engine      |
| & Audit | | Suppliers | | Inventory  | | Pandas/NumPy/Sklearn |
+----+----+ +-----+-----+ +-----+------+ +----------+-----------+
     |            |             |                   |
     v            v             v                   v
+---------------------------------------+   +-------------------+
|   PostgreSQL 16 / SQLite Database     |   | Joblib Artifacts  |
|   Normalized ACID Ledger & History    |   | backend/ml_artifacts/
+---------------------------------------+   +-------------------+
```

## Backend Module Responsibilities

- `apps/accounts`: Custom `User`, `Role`, `LoginActivity`, `PasswordResetToken` (offline local reset), JWT auth, RBAC enforcement.
- `apps/stores`: `Store`, `SystemSetting`, multi-store comparison, `resolve_store_for_request` scoping.
- `apps/products`: `Category`, `Product`, `ProductHistory`, CSV import/export, bulk updates.
- `apps/suppliers`: `Supplier`, `SupplierProduct`, `PurchaseOrder`, `PurchaseOrderItem`, atomic PO receiving, supplier performance scoring.
- `apps/inventory`: `InventoryTransaction`, `StockReconciliation`, `apply_stock_movement` with `select_for_update()` preventing negative stock.
- `apps/sales`: `Sale`, `SaleItem`, transactional multi-item checkout, PDF invoice rendering, Business Overview analytics.
- `apps/forecasting`: `UploadedDataset`, `HistoricalSale`, `MLModelVersion`, `ForecastResult`, integration with `ml_engine`.
- `apps/profit_analytics`: Gross profit & margin analysis, SKU performance classification, non-destructive What-If simulator.
- `apps/recommendations`: `InventoryRecommendation` reorder point engine & reorder policy simulation.
- `apps/notifications`: Database-driven internal alert center & automated store threshold/margin/expiry scanner.
- `apps/reports`: Multi-format report generator (`csv`, `xlsx`, `pdf`) across 8 operational reports.
- `apps/audit`: `AuditLog` immutable activity log & standardized API exception handling.
