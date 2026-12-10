export type RoleCode = 'super_admin' | 'store_owner' | 'inventory_manager' | 'sales_analyst';

export interface Store {
  id: number;
  code: string;
  name: string;
  address: string;
  city: string;
  state: string;
  country: string;
  phone: string;
  email: string;
  currency_code: string;
  currency_symbol: string;
  tax_rate_percent: string;
  is_active: boolean;
  product_count?: number;
}

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  job_title: string;
  account_status: 'active' | 'suspended' | 'pending';
  role_code: RoleCode;
  role_name: string;
  assigned_stores_detail: Store[];
  active_store: number | null;
  active_store_detail: Store | null;
  last_login: string | null;
  created_at: string;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string;
  target_margin_percent: string;
  product_count?: number;
}

export interface Product {
  id: number;
  store: number;
  store_name: string;
  sku: string;
  name: string;
  description: string;
  category: number;
  category_name: string;
  brand: string;
  purchase_price: string;
  selling_price: string;
  current_stock: number;
  minimum_stock: number;
  maximum_stock: number;
  supplier: number | null;
  supplier_name: string | null;
  image_url: string;
  expiry_date: string | null;
  is_active: boolean;
  is_synthetic: boolean;
  unit_gross_profit: string;
  gross_margin_percent: number;
  stock_status: 'out_of_stock' | 'low_stock' | 'overstock' | 'healthy';
  created_at: string;
  updated_at: string;
}

export interface SaleItem {
  id: number;
  product: number;
  product_name: string;
  product_sku: string;
  category_name: string;
  quantity: number;
  unit_selling_price: string;
  unit_purchase_price: string;
  discount_amount: string;
  line_subtotal: string;
  line_cogs: string;
  line_profit: string;
}

export interface Sale {
  id: number;
  store: number;
  store_name: string;
  invoice_number: string;
  sold_at: string;
  customer_name: string;
  customer_email: string;
  subtotal: string;
  discount_amount: string;
  tax_amount: string;
  total_amount: string;
  net_revenue: string;
  total_cogs: string;
  gross_profit: string;
  gross_margin_percent: number;
  payment_status: 'paid' | 'pending' | 'partial' | 'refunded';
  payment_method: 'cash' | 'card' | 'upi' | 'bank_transfer';
  notes: string;
  is_synthetic: boolean;
  items: SaleItem[];
}

export interface MLModelVersion {
  id: number;
  model_name: string;
  algorithm: string;
  version_tag: string;
  hyperparameters: Record<string, any>;
  mae: number;
  rmse: number;
  r2_score: number;
  wape: number;
  training_rows: number;
  test_rows: number;
  validation_series: { date: string; actual: number; predicted: number }[];
  is_active: boolean;
  trained_at: string;
}

export interface InventoryRecommendation {
  id: number;
  product: number;
  sku: string;
  product_name: string;
  category: string;
  supplier_name: string | null;
  unit_cost: string;
  status:
    | 'reorder_now'
    | 'maintain'
    | 'reduce_purchasing'
    | 'excess_inventory'
    | 'stockout_warning'
    | 'slow_moving';
  current_stock: number;
  pending_purchase_qty: number;
  avg_daily_sales: number;
  forecasted_lead_time_demand: number;
  safety_stock: number;
  reorder_point: number;
  target_stock: number;
  suggested_reorder_qty: number;
  estimated_reorder_cost: number;
  lead_time_days: number;
  explanation: string;
  movement_class: string;
  profitability_class: string;
}

export interface NotificationItem {
  id: number;
  alert_type: string;
  severity: 'info' | 'warning' | 'critical';
  title: string;
  message: string;
  related_product: number | null;
  product_name: string | null;
  product_sku: string | null;
  is_read: boolean;
  created_at: string;
}

export interface Supplier {
  id: number;
  store: number;
  code: string;
  name: string;
  contact_person: string;
  email: string;
  phone: string;
  address: string;
  default_lead_time_days: number;
  payment_terms: string;
  rating: string;
  is_active: boolean;
  product_count: number;
  po_count: number;
}
