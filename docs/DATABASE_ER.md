# RetailMind Database Entity-Relationship Diagram

```mermaid
erDiagram
    Role ||--o{ User : assigns
    Store ||--o{ User : active_store
    User }o--o{ Store : assigned_stores
    User ||--o{ LoginActivity : logs
    User ||--o{ AuditLog : performs

    Store ||--o{ Product : stocks
    Category ||--o{ Product : classifies
    Supplier ||--o{ Product : supplies
    Product ||--o{ ProductHistory : tracks

    Supplier ||--o{ SupplierProduct : maps
    Product ||--o{ SupplierProduct : mapped_to
    Store ||--o{ PurchaseOrder : issues
    Supplier ||--o{ PurchaseOrder : fulfills
    PurchaseOrder ||--o{ PurchaseOrderItem : contains
    Product ||--o{ PurchaseOrderItem : ordered_in

    Store ||--o{ Sale : records
    Sale ||--o{ SaleItem : contains
    Product ||--o{ SaleItem : sold_in

    Store ||--o{ InventoryTransaction : logs
    Product ||--o{ InventoryTransaction : adjusts
    Store ||--o{ StockReconciliation : audits
    Product ||--o{ StockReconciliation : counted_in

    Store ||--o{ UploadedDataset : ingests
    UploadedDataset ||--o{ HistoricalSale : imports
    Store ||--o{ HistoricalSale : stores
    Store ||--o{ MLModelVersion : trains
    MLModelVersion ||--o{ ForecastResult : predicts
    Product ||--o{ ForecastResult : forecasted_for

    Store ||--o{ InventoryRecommendation : recommends
    Product ||--o{ InventoryRecommendation : evaluated_for
    Store ||--o{ Notification : raises
    Product ||--o{ Notification : triggers
```

## Integrity Constraints & Indexes

- `Product`: `unique_together = (store, sku)`, indexed on `(store, category)` and `(store, current_stock)`.
- `Supplier`: `unique_together = (store, code)`.
- `HistoricalSale`: `unique_together = (store, record_hash)` preventing duplicate row ingestion.
- `Sale` & `PurchaseOrder`: unique `invoice_number` and `po_number`.
- `InventoryTransaction`: atomic updates via `select_for_update()` rejecting any transaction resulting in `stock_after < 0`.
