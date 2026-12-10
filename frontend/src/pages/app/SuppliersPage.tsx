import React, { useCallback, useEffect, useState } from 'react';
import { Check, Plus, Truck } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { Product, Supplier } from '../../types';
import { formatCurrency, formatDate } from '../../utils/format';
import { Badge, Button, LoadingState, Modal, Panel } from '../../components/ui/Primitives';

export function SuppliersPage() {
  const { activeStore, user } = useAuth();
  const { pushToast } = useToast();
  const canEdit = user?.role_code !== 'sales_analyst';

  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [performance, setPerformance] = useState<any[]>([]);
  const [pos, setPos] = useState<any[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  const [supModal, setSupModal] = useState(false);
  const [supForm, setSupForm] = useState({
    code: '',
    name: '',
    contact_person: '',
    email: '',
    phone: '',
    default_lead_time_days: 5,
    payment_terms: 'Net 30',
  });

  const [poModal, setPoModal] = useState(false);
  const [poForm, setPoForm] = useState({
    supplier: '',
    order_date: new Date().toISOString().slice(0, 10),
    expected_delivery_date: '',
    product: '',
    quantity_ordered: 25,
    unit_cost: '5.00',
    notes: '',
  });

  const loadSuppliers = useCallback(async () => {
    setLoading(true);
    try {
      const [sRes, pRes, poRes, prodRes] = await Promise.all([
        api.get('/suppliers/'),
        api.get('/suppliers/performance/'),
        api.get('/suppliers/purchase-orders/'),
        api.get('/products/', { params: { page_size: 100 } }),
      ]);
      const sList = sRes.data.results || sRes.data;
      const prodList = prodRes.data.results || prodRes.data;
      setSuppliers(sList);
      setPerformance(pRes.data.suppliers || []);
      setPos(poRes.data.results || poRes.data);
      setProducts(prodList);
      if (sList.length > 0 && !poForm.supplier) {
        setPoForm((prev) => ({ ...prev, supplier: String(sList[0].id) }));
      }
      if (prodList.length > 0 && !poForm.product) {
        setPoForm((prev) => ({
          ...prev,
          product: String(prodList[0].id),
          unit_cost: prodList[0].purchase_price,
        }));
      }
    } finally {
      setLoading(false);
    }
  }, [activeStore?.id]);

  useEffect(() => {
    loadSuppliers();
  }, [loadSuppliers]);

  const handleCreateSupplier = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/suppliers/', supForm);
      pushToast(`Added supplier ${supForm.name}`, 'success');
      setSupModal(false);
      loadSuppliers();
    } catch (err) {
      pushToast('Failed to add supplier', 'error', extractErrorMessage(err));
    }
  };

  const handleCreatePo = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/suppliers/purchase-orders/', {
        supplier: Number(poForm.supplier),
        order_date: poForm.order_date,
        expected_delivery_date: poForm.expected_delivery_date || null,
        notes: poForm.notes,
        items: [
          {
            product: Number(poForm.product),
            quantity_ordered: Number(poForm.quantity_ordered),
            unit_cost: poForm.unit_cost,
          },
        ],
      });
      pushToast('Purchase order created', 'success');
      setPoModal(false);
      loadSuppliers();
    } catch (err) {
      pushToast('Failed to create PO', 'error', extractErrorMessage(err));
    }
  };

  const handleReceivePo = async (poId: number) => {
    try {
      await api.post(`/suppliers/purchase-orders/${poId}/receive/`);
      pushToast('Purchase order received into inventory ledger', 'success');
      loadSuppliers();
    } catch (err) {
      pushToast('Receive failed', 'error', extractErrorMessage(err));
    }
  };

  if (loading && suppliers.length === 0) return <LoadingState label="Loading local suppliers and purchase orders..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Procurement</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Local Suppliers &amp; Purchase Orders
          </h1>
        </div>
        {canEdit && (
          <div className="flex gap-2">
            <Button size="sm" variant="secondary" onClick={() => setSupModal(true)}>
              <Plus className="h-3.5 w-3.5" />
              Add Supplier
            </Button>
            <Button size="sm" variant="primary" onClick={() => setPoModal(true)}>
              <Truck className="h-3.5 w-3.5" />
              New Purchase Order
            </Button>
          </div>
        )}
      </div>

      {/* Supplier Performance Table */}
      <Panel title="Supplier Directory & Lead-Time Evaluation">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-sand-200 text-charcoal-700">
                <th className="py-2 font-semibold">Supplier</th>
                <th className="py-2 text-right font-semibold">Default Lead</th>
                <th className="py-2 text-right font-semibold">Actual Avg Lead</th>
                <th className="py-2 text-right font-semibold">On-Time Rate</th>
                <th className="py-2 text-right font-semibold">SKUs</th>
                <th className="py-2 text-right font-semibold">Total Spend</th>
                <th className="py-2 text-right font-semibold">Rating</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand-100">
              {performance.map((s) => (
                <tr key={s.supplier_id}>
                  <td className="py-2.5">
                    <p className="font-medium text-charcoal-900">{s.name}</p>
                    <p className="font-mono text-[10px] text-charcoal-700">{s.code}</p>
                  </td>
                  <td className="py-2.5 text-right font-mono">{s.default_lead_time_days}d</td>
                  <td className="py-2.5 text-right font-mono">{s.avg_actual_lead_time_days}d</td>
                  <td className="py-2.5 text-right font-mono">{s.on_time_rate_percent}%</td>
                  <td className="py-2.5 text-right font-mono">{s.supplied_products}</td>
                  <td className="py-2.5 text-right tabular-nums">{formatCurrency(s.total_spend)}</td>
                  <td className="py-2.5 text-right font-mono font-semibold text-forest-700">{s.rating} / 5</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      {/* Purchase Orders */}
      <Panel title="Purchase Orders">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-sand-200 text-charcoal-700">
                <th className="py-2 font-semibold">PO #</th>
                <th className="py-2 font-semibold">Supplier</th>
                <th className="py-2 font-semibold">Order Date</th>
                <th className="py-2 font-semibold">Expected Delivery</th>
                <th className="py-2 text-right font-semibold">Total Cost</th>
                <th className="py-2 font-semibold">Status</th>
                <th className="py-2 text-right font-semibold">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand-100">
              {pos.map((po) => (
                <tr key={po.id}>
                  <td className="py-2.5 font-mono font-medium text-charcoal-900">{po.po_number}</td>
                  <td className="py-2.5">{po.supplier_name}</td>
                  <td className="py-2.5">{formatDate(po.order_date)}</td>
                  <td className="py-2.5">{formatDate(po.expected_delivery_date)}</td>
                  <td className="py-2.5 text-right tabular-nums font-semibold">{formatCurrency(po.total_cost)}</td>
                  <td className="py-2.5">
                    <Badge tone={po.status === 'received' ? 'forest' : 'amber'}>{po.status.replace(/_/g, ' ')}</Badge>
                  </td>
                  <td className="py-2.5 text-right">
                    {canEdit && po.status !== 'received' && po.status !== 'cancelled' && (
                      <Button size="sm" variant="primary" onClick={() => handleReceivePo(po.id)}>
                        <Check className="h-3 w-3" />
                        Receive Stock
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      {/* Add Supplier Modal */}
      <Modal open={supModal} onClose={() => setSupModal(false)} title="Add Local Supplier">
        <form onSubmit={handleCreateSupplier} className="space-y-3.5">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">Supplier Code</label>
              <input
                required
                value={supForm.code}
                onChange={(e) => setSupForm({ ...supForm, code: e.target.value })}
                placeholder="SUP-LOCAL-01"
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Company Name</label>
              <input
                required
                value={supForm.name}
                onChange={(e) => setSupForm({ ...supForm, name: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">Contact Person</label>
              <input
                value={supForm.contact_person}
                onChange={(e) => setSupForm({ ...supForm, contact_person: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Default Lead Time (Days)</label>
              <input
                type="number"
                min={1}
                value={supForm.default_lead_time_days}
                onChange={(e) => setSupForm({ ...supForm, default_lead_time_days: Number(e.target.value) })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">Email</label>
              <input
                type="email"
                value={supForm.email}
                onChange={(e) => setSupForm({ ...supForm, email: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Phone</label>
              <input
                value={supForm.phone}
                onChange={(e) => setSupForm({ ...supForm, phone: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setSupModal(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Save Supplier
            </Button>
          </div>
        </form>
      </Modal>

      {/* New Purchase Order Modal */}
      <Modal open={poModal} onClose={() => setPoModal(false)} title="Create Purchase Order">
        <form onSubmit={handleCreatePo} className="space-y-3.5">
          <div>
            <label className="block text-xs font-medium">Supplier</label>
            <select
              required
              value={poForm.supplier}
              onChange={(e) => setPoForm({ ...poForm, supplier: e.target.value })}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            >
              {suppliers.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.default_lead_time_days}d lead)
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">Order Date</label>
              <input
                type="date"
                required
                value={poForm.order_date}
                onChange={(e) => setPoForm({ ...poForm, order_date: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Expected Delivery</label>
              <input
                type="date"
                value={poForm.expected_delivery_date}
                onChange={(e) => setPoForm({ ...poForm, expected_delivery_date: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium">Product</label>
            <select
              required
              value={poForm.product}
              onChange={(e) => {
                const p = products.find((x) => x.id === Number(e.target.value));
                setPoForm({
                  ...poForm,
                  product: e.target.value,
                  unit_cost: p ? p.purchase_price : poForm.unit_cost,
                });
              }}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            >
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.sku})
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">Order Quantity</label>
              <input
                type="number"
                min={1}
                required
                value={poForm.quantity_ordered}
                onChange={(e) => setPoForm({ ...poForm, quantity_ordered: Number(e.target.value) })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Unit Cost ($)</label>
              <input
                type="number"
                step="0.01"
                required
                value={poForm.unit_cost}
                onChange={(e) => setPoForm({ ...poForm, unit_cost: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setPoModal(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Submit Purchase Order
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
