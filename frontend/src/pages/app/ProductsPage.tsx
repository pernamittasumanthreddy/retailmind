import React, { useCallback, useEffect, useState } from 'react';
import { Download, History, Layers, Plus, Search, Trash2, Upload, Edit3 } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { Category, Product, Supplier } from '../../types';
import { formatCurrency, formatDateTime, formatPercent } from '../../utils/format';
import { Badge, Button, EmptyState, LoadingState, Modal, Panel } from '../../components/ui/Primitives';

const emptyProductForm = {
  sku: '',
  name: '',
  description: '',
  category: '',
  brand: '',
  purchase_price: '',
  selling_price: '',
  current_stock: '0',
  minimum_stock: '10',
  maximum_stock: '150',
  supplier: '',
  expiry_date: '',
};

export function ProductsPage() {
  const { activeStore, user } = useAuth();
  const { pushToast } = useToast();
  const canWrite = user?.role_code !== 'sales_analyst';

  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [stockFilter, setStockFilter] = useState('');
  const [ordering, setOrdering] = useState('name');
  const [page, setPage] = useState(1);
  const [totalCount, setTotalCount] = useState(0);

  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [form, setForm] = useState(emptyProductForm);

  const [bulkOpen, setBulkOpen] = useState(false);
  const [bulkUpdates, setBulkUpdates] = useState({ selling_price: '', minimum_stock: '' });

  const [historyProduct, setHistoryProduct] = useState<Product | null>(null);
  const [historyRows, setHistoryRows] = useState<any[]>([]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [prodRes, catRes, supRes] = await Promise.all([
        api.get('/products/', {
          params: {
            search: search || undefined,
            category: categoryFilter || undefined,
            stock_status: stockFilter || undefined,
            ordering,
            page,
          },
        }),
        api.get('/products/categories/'),
        api.get('/suppliers/'),
      ]);
      setProducts(prodRes.data.results || prodRes.data);
      setTotalCount(prodRes.data.count ?? (prodRes.data.results || prodRes.data).length);
      setCategories(catRes.data.results || catRes.data);
      setSuppliers(supRes.data.results || supRes.data);
    } finally {
      setLoading(false);
    }
  }, [search, categoryFilter, stockFilter, ordering, page, activeStore?.id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openCreate = () => {
    setEditingProduct(null);
    setForm({ ...emptyProductForm, category: categories[0]?.id ? String(categories[0].id) : '' });
    setModalOpen(true);
  };

  const openEdit = (p: Product) => {
    setEditingProduct(p);
    setForm({
      sku: p.sku,
      name: p.name,
      description: p.description,
      category: String(p.category),
      brand: p.brand,
      purchase_price: p.purchase_price,
      selling_price: p.selling_price,
      current_stock: String(p.current_stock),
      minimum_stock: String(p.minimum_stock),
      maximum_stock: String(p.maximum_stock),
      supplier: p.supplier ? String(p.supplier) : '',
      expiry_date: p.expiry_date || '',
    });
    setModalOpen(true);
  };

  const handleSaveProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload: Record<string, any> = {
      sku: form.sku,
      name: form.name,
      description: form.description,
      category: Number(form.category),
      brand: form.brand,
      purchase_price: form.purchase_price,
      selling_price: form.selling_price,
      current_stock: Number(form.current_stock),
      minimum_stock: Number(form.minimum_stock),
      maximum_stock: Number(form.maximum_stock),
      supplier: form.supplier ? Number(form.supplier) : null,
      expiry_date: form.expiry_date || null,
    };
    try {
      if (editingProduct) {
        await api.patch(`/products/${editingProduct.id}/`, payload);
        pushToast(`Updated ${form.name}`, 'success');
      } else {
        await api.post('/products/', payload);
        pushToast(`Added ${form.name}`, 'success');
      }
      setModalOpen(false);
      loadData();
    } catch (err) {
      pushToast('Failed to save product', 'error', extractErrorMessage(err));
    }
  };

  const handleDelete = async (p: Product) => {
    if (!window.confirm(`Delete product ${p.name} (${p.sku})?`)) return;
    try {
      await api.delete(`/products/${p.id}/`);
      pushToast(`Deleted ${p.sku}`, 'info');
      loadData();
    } catch (err) {
      pushToast('Cannot delete product', 'error', extractErrorMessage(err));
    }
  };

  const handleCsvExport = async () => {
    const res = await api.get('/products/export-csv/', { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'retailmind_products.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCsvImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    try {
      const res = await api.post('/products/import-csv/', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      pushToast(
        `CSV imported: ${res.data.created_count} created, ${res.data.updated_count} updated`,
        'success',
      );
      loadData();
    } catch (err) {
      pushToast('Product CSV import failed', 'error', extractErrorMessage(err));
    } finally {
      e.target.value = '';
    }
  };

  const handleBulkSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const updates: Record<string, any> = {};
    if (bulkUpdates.selling_price) updates.selling_price = bulkUpdates.selling_price;
    if (bulkUpdates.minimum_stock) updates.minimum_stock = Number(bulkUpdates.minimum_stock);
    try {
      await api.post('/products/bulk-update/', { product_ids: selectedIds, updates });
      pushToast(`Updated ${selectedIds.length} products`, 'success');
      setBulkOpen(false);
      setSelectedIds([]);
      loadData();
    } catch (err) {
      pushToast('Bulk update failed', 'error', extractErrorMessage(err));
    }
  };

  const openHistory = async (p: Product) => {
    setHistoryProduct(p);
    const res = await api.get(`/products/${p.id}/history/`);
    setHistoryRows(res.data || []);
  };

  const toggleSelect = (id: number) =>
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Product Management</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">SKU Catalog &amp; Pricing</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" size="sm" onClick={handleCsvExport}>
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </Button>
          {canWrite && (
            <>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-sand-300 bg-white px-3 py-1.5 text-xs font-medium text-charcoal-900 hover:bg-sand-100">
                <Upload className="h-3.5 w-3.5" />
                Import CSV
                <input type="file" accept=".csv" className="hidden" onChange={handleCsvImport} />
              </label>
              {selectedIds.length > 0 && (
                <Button variant="accent" size="sm" onClick={() => setBulkOpen(true)}>
                  <Layers className="h-3.5 w-3.5" />
                  Bulk Edit ({selectedIds.length})
                </Button>
              )}
              <Button variant="primary" size="sm" onClick={openCreate}>
                <Plus className="h-3.5 w-3.5" />
                Add Product
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Filters */}
      <Panel>
        <div className="grid gap-3 sm:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-charcoal-700" />
            <input
              value={search}
              onChange={(e) => {
                setPage(1);
                setSearch(e.target.value);
              }}
              placeholder="Search SKU, product, brand..."
              className="w-full rounded-md border border-sand-300 bg-sand-50 py-1.5 pl-9 pr-3 text-sm"
            />
          </div>
          <select
            value={categoryFilter}
            onChange={(e) => {
              setPage(1);
              setCategoryFilter(e.target.value);
            }}
            className="rounded-md border border-sand-300 bg-sand-50 px-3 py-1.5 text-sm"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <select
            value={stockFilter}
            onChange={(e) => {
              setPage(1);
              setStockFilter(e.target.value);
            }}
            className="rounded-md border border-sand-300 bg-sand-50 px-3 py-1.5 text-sm"
          >
            <option value="">All Stock States</option>
            <option value="healthy">Healthy Stock</option>
            <option value="low_stock">Low Stock</option>
            <option value="out_of_stock">Out of Stock</option>
            <option value="overstock">Overstock</option>
          </select>
          <select
            value={ordering}
            onChange={(e) => setOrdering(e.target.value)}
            className="rounded-md border border-sand-300 bg-sand-50 px-3 py-1.5 text-sm"
          >
            <option value="name">Sort: Name (A-Z)</option>
            <option value="-current_stock">Sort: Highest Stock</option>
            <option value="current_stock">Sort: Lowest Stock</option>
            <option value="-selling_price">Sort: Highest Price</option>
          </select>
        </div>
      </Panel>

      {loading ? (
        <LoadingState />
      ) : products.length === 0 ? (
        <EmptyState
          title="No products matched"
          description="Try clearing search filters or add your first retail product."
          action={canWrite ? <Button onClick={openCreate}>Add Product</Button> : undefined}
        />
      ) : (
        <Panel>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  {canWrite && <th className="py-2 pr-2" />}
                  <th className="py-2 font-semibold">SKU / Name</th>
                  <th className="py-2 font-semibold">Category</th>
                  <th className="py-2 text-right font-semibold">Cost</th>
                  <th className="py-2 text-right font-semibold">Price</th>
                  <th className="py-2 text-right font-semibold">Margin</th>
                  <th className="py-2 text-right font-semibold">Stock</th>
                  <th className="py-2 font-semibold">Status</th>
                  <th className="py-2 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {products.map((p) => (
                  <tr key={p.id} className="hover:bg-sand-50">
                    {canWrite && (
                      <td className="py-2.5 pr-2">
                        <input
                          type="checkbox"
                          checked={selectedIds.includes(p.id)}
                          onChange={() => toggleSelect(p.id)}
                        />
                      </td>
                    )}
                    <td className="py-2.5">
                      <p className="font-medium text-charcoal-900">{p.name}</p>
                      <p className="font-mono text-[11px] text-charcoal-700">
                        {p.sku} {p.brand ? `• ${p.brand}` : ''}
                      </p>
                    </td>
                    <td className="py-2.5 text-charcoal-700">{p.category_name}</td>
                    <td className="py-2.5 text-right tabular-nums">{formatCurrency(p.purchase_price)}</td>
                    <td className="py-2.5 text-right font-medium tabular-nums">{formatCurrency(p.selling_price)}</td>
                    <td className="py-2.5 text-right tabular-nums">{formatPercent(p.gross_margin_percent)}</td>
                    <td className="py-2.5 text-right font-mono">
                      {p.current_stock}
                      <span className="text-[10px] text-charcoal-700"> / min {p.minimum_stock}</span>
                    </td>
                    <td className="py-2.5">
                      <Badge
                        tone={
                          p.stock_status === 'out_of_stock'
                            ? 'danger'
                            : p.stock_status === 'low_stock'
                              ? 'amber'
                              : p.stock_status === 'overstock'
                                ? 'terracotta'
                                : 'forest'
                        }
                      >
                        {p.stock_status.replace(/_/g, ' ')}
                      </Badge>
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          onClick={() => openHistory(p)}
                          title="View product history"
                          className="rounded p-1 text-charcoal-700 hover:bg-sand-100"
                        >
                          <History className="h-3.5 w-3.5" />
                        </button>
                        {canWrite && (
                          <>
                            <button
                              onClick={() => openEdit(p)}
                              title="Edit product"
                              className="rounded p-1 text-forest-700 hover:bg-forest-50"
                            >
                              <Edit3 className="h-3.5 w-3.5" />
                            </button>
                            <button
                              onClick={() => handleDelete(p)}
                              title="Delete product"
                              className="rounded p-1 text-red-700 hover:bg-red-50"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-4 flex items-center justify-between border-t border-sand-200 pt-3 text-xs text-charcoal-700">
            <span>Showing {products.length} of {totalCount} SKUs</span>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <Button
                size="sm"
                variant="secondary"
                disabled={products.length < 25}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </Panel>
      )}

      {/* Add / Edit Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingProduct ? `Edit ${editingProduct.sku}` : 'Add Retail Product'}
      >
        <form onSubmit={handleSaveProduct} className="space-y-3.5">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">SKU</label>
              <input
                required
                value={form.sku}
                onChange={(e) => setForm({ ...form, sku: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Product Name</label>
              <input
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">Category</label>
              <select
                required
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              >
                <option value="">Select category</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium">Supplier</label>
              <select
                value={form.supplier}
                onChange={(e) => setForm({ ...form, supplier: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              >
                <option value="">Unassigned</option>
                {suppliers.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-medium">Purchase Price</label>
              <input
                type="number"
                step="0.01"
                required
                value={form.purchase_price}
                onChange={(e) => setForm({ ...form, purchase_price: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Selling Price</label>
              <input
                type="number"
                step="0.01"
                required
                value={form.selling_price}
                onChange={(e) => setForm({ ...form, selling_price: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Brand</label>
              <input
                value={form.brand}
                onChange={(e) => setForm({ ...form, brand: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-4">
            <div>
              <label className="block text-xs font-medium">Stock</label>
              <input
                type="number"
                required
                value={form.current_stock}
                onChange={(e) => setForm({ ...form, current_stock: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Min Stock</label>
              <input
                type="number"
                required
                value={form.minimum_stock}
                onChange={(e) => setForm({ ...form, minimum_stock: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Max Stock</label>
              <input
                type="number"
                required
                value={form.maximum_stock}
                onChange={(e) => setForm({ ...form, maximum_stock: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Expiry Date</label>
              <input
                type="date"
                value={form.expiry_date}
                onChange={(e) => setForm({ ...form, expiry_date: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Save Product
            </Button>
          </div>
        </form>
      </Modal>

      {/* Bulk Update Modal */}
      <Modal open={bulkOpen} onClose={() => setBulkOpen(false)} title={`Bulk Update (${selectedIds.length} SKUs)`}>
        <form onSubmit={handleBulkSave} className="space-y-4">
          <div>
            <label className="block text-xs font-medium">New Selling Price (leave blank to keep unchanged)</label>
            <input
              type="number"
              step="0.01"
              value={bulkUpdates.selling_price}
              onChange={(e) => setBulkUpdates({ ...bulkUpdates, selling_price: e.target.value })}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium">New Minimum Stock (leave blank to keep unchanged)</label>
            <input
              type="number"
              value={bulkUpdates.minimum_stock}
              onChange={(e) => setBulkUpdates({ ...bulkUpdates, minimum_stock: e.target.value })}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setBulkOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Apply Updates
            </Button>
          </div>
        </form>
      </Modal>

      {/* History Modal */}
      <Modal
        open={Boolean(historyProduct)}
        onClose={() => setHistoryProduct(null)}
        title={`Change History — ${historyProduct?.name || ''}`}
      >
        {historyRows.length === 0 ? (
          <p className="text-xs text-charcoal-700">No field changes recorded yet.</p>
        ) : (
          <div className="space-y-2.5 text-xs">
            {historyRows.map((h) => (
              <div key={h.id} className="rounded border border-sand-200 bg-sand-50 p-3">
                <div className="flex justify-between font-semibold text-charcoal-900">
                  <span>{h.field_name}</span>
                  <span className="text-charcoal-700">{formatDateTime(h.changed_at)}</span>
                </div>
                <p className="mt-1 text-charcoal-700">
                  {h.old_value || '—'} &rarr; <span className="font-medium text-charcoal-900">{h.new_value}</span>
                </p>
                <p className="mt-0.5 text-[11px] text-charcoal-700">By {h.changed_by_email}</p>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
}
