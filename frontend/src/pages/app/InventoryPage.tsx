import React, { useCallback, useEffect, useState } from 'react';
import { ArrowDownLeft, ArrowUpRight, ClipboardList, Sliders } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { Product } from '../../types';
import { formatCurrency, formatDateTime, formatNumber } from '../../utils/format';
import { Badge, Button, LoadingState, Modal, Panel, StatTile } from '../../components/ui/Primitives';

export function InventoryPage() {
  const { activeStore, user } = useAuth();
  const { pushToast } = useToast();
  const canEdit = user?.role_code !== 'sales_analyst';

  const [summary, setSummary] = useState<any>(null);
  const [transactions, setTransactions] = useState<any[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<'ledger' | 'alerts' | 'expiring'>('ledger');

  const [moveModal, setMoveModal] = useState<'stock-in' | 'stock-out' | 'adjust' | 'reconcile' | null>(null);
  const [selectedProduct, setSelectedProduct] = useState('');
  const [qtyValue, setQtyValue] = useState('10');
  const [note, setNote] = useState('');

  const loadInventory = useCallback(async () => {
    setLoading(true);
    try {
      const [sumRes, txRes, prodRes] = await Promise.all([
        api.get('/inventory/summary/'),
        api.get('/inventory/transactions/'),
        api.get('/products/', { params: { page_size: 100 } }),
      ]);
      setSummary(sumRes.data);
      setTransactions(txRes.data.results || txRes.data);
      const pList = prodRes.data.results || prodRes.data;
      setProducts(pList);
      if (pList.length > 0 && !selectedProduct) {
        setSelectedProduct(String(pList[0].id));
      }
    } finally {
      setLoading(false);
    }
  }, [activeStore?.id]);

  useEffect(() => {
    loadInventory();
  }, [loadInventory]);

  const handleMovementSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!moveModal || !selectedProduct) return;
    try {
      if (moveModal === 'stock-in' || moveModal === 'stock-out') {
        await api.post(`/inventory/${moveModal}/`, {
          product: Number(selectedProduct),
          quantity: Number(qtyValue),
          note,
        });
      } else if (moveModal === 'adjust') {
        await api.post('/inventory/adjust/', {
          product: Number(selectedProduct),
          quantity_delta: Number(qtyValue),
          reason: note || 'Manual inventory adjustment',
        });
      } else if (moveModal === 'reconcile') {
        await api.post('/inventory/reconcile/', {
          product: Number(selectedProduct),
          counted_quantity: Number(qtyValue),
          reason: note || 'Cycle count verification',
        });
      }
      pushToast('Inventory ledger updated', 'success');
      setMoveModal(null);
      setNote('');
      loadInventory();
    } catch (err) {
      pushToast('Inventory update rejected', 'error', extractErrorMessage(err));
    }
  };

  if (loading && !summary) return <LoadingState label="Loading stock ledger and valuation..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Inventory Control</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">Stock Movements &amp; Valuation</h1>
        </div>
        {canEdit && (
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="primary" onClick={() => setMoveModal('stock-in')}>
              <ArrowDownLeft className="h-3.5 w-3.5" />
              Stock In
            </Button>
            <Button size="sm" variant="secondary" onClick={() => setMoveModal('stock-out')}>
              <ArrowUpRight className="h-3.5 w-3.5" />
              Stock Out
            </Button>
            <Button size="sm" variant="secondary" onClick={() => setMoveModal('adjust')}>
              <Sliders className="h-3.5 w-3.5" />
              Adjust
            </Button>
            <Button size="sm" variant="accent" onClick={() => setMoveModal('reconcile')}>
              <ClipboardList className="h-3.5 w-3.5" />
              Cycle Count
            </Button>
          </div>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile
          label="Cost Valuation"
          value={formatCurrency(summary?.total_cost_valuation)}
          hint={`${formatNumber(summary?.total_units)} units across ${summary?.total_skus || 0} SKUs`}
          tone="forest"
        />
        <StatTile
          label="Retail Valuation"
          value={formatCurrency(summary?.total_retail_valuation)}
          hint={`Potential GP: ${formatCurrency(summary?.potential_gross_profit)}`}
        />
        <StatTile
          label="Inventory Turnover"
          value={`${summary?.annualized_turnover_ratio || 0}x / yr`}
          hint={`~${summary?.days_of_inventory_on_hand || 0} days on hand`}
          tone="forest"
        />
        <StatTile
          label="Expiring / Stock Risk"
          value={`${summary?.low_stock_count || 0} Low • ${summary?.expiring_soon_count || 0} Exp`}
          hint={`${summary?.out_of_stock_count || 0} out of stock, ${summary?.overstock_count || 0} overstock`}
          tone="terracotta"
        />
      </div>

      <div className="flex gap-2">
        <Button size="sm" variant={tab === 'ledger' ? 'primary' : 'secondary'} onClick={() => setTab('ledger')}>
          Transaction Ledger
        </Button>
        <Button size="sm" variant={tab === 'alerts' ? 'primary' : 'secondary'} onClick={() => setTab('alerts')}>
          Low / Out / Overstock ({(summary?.low_stock_count || 0) + (summary?.out_of_stock_count || 0) + (summary?.overstock_count || 0)})
        </Button>
        <Button size="sm" variant={tab === 'expiring' ? 'primary' : 'secondary'} onClick={() => setTab('expiring')}>
          Expiring Soon ({summary?.expiring_soon_count || 0})
        </Button>
      </div>

      {tab === 'ledger' && (
        <Panel title="Permanent Inventory Movement Ledger">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2 font-semibold">Timestamp</th>
                  <th className="py-2 font-semibold">Product</th>
                  <th className="py-2 font-semibold">Type</th>
                  <th className="py-2 text-right font-semibold">Delta</th>
                  <th className="py-2 text-right font-semibold">Before &rarr; After</th>
                  <th className="py-2 font-semibold">Note</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {transactions.map((tx) => (
                  <tr key={tx.id}>
                    <td className="py-2 text-charcoal-700">{formatDateTime(tx.created_at)}</td>
                    <td className="py-2 font-medium text-charcoal-900">
                      {tx.product_name} <span className="font-mono text-[10px] text-charcoal-700">{tx.product_sku}</span>
                    </td>
                    <td className="py-2">
                      <Badge tone={tx.quantity_delta >= 0 ? 'forest' : 'terracotta'}>
                        {tx.transaction_type.replace(/_/g, ' ')}
                      </Badge>
                    </td>
                    <td className="py-2 text-right font-mono font-semibold">
                      {tx.quantity_delta >= 0 ? `+${tx.quantity_delta}` : tx.quantity_delta}
                    </td>
                    <td className="py-2 text-right font-mono">
                      {tx.stock_before} &rarr; {tx.stock_after}
                    </td>
                    <td className="py-2 text-charcoal-700">{tx.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {tab === 'alerts' && (
        <div className="grid gap-6 lg:grid-cols-3">
          {[
            { title: 'Out of Stock', rows: summary?.out_of_stock_items || [], tone: 'danger' as const },
            { title: 'Low Stock', rows: summary?.low_stock_items || [], tone: 'amber' as const },
            { title: 'Overstock', rows: summary?.overstock_items || [], tone: 'terracotta' as const },
          ].map((group) => (
            <Panel key={group.title} title={`${group.title} (${group.rows.length})`}>
              <div className="space-y-2 text-xs">
                {group.rows.length === 0 ? (
                  <p className="text-charcoal-700">None detected.</p>
                ) : (
                  group.rows.map((item: any) => (
                    <div key={item.id} className="flex items-center justify-between rounded border border-sand-200 p-2.5">
                      <div>
                        <p className="font-semibold text-charcoal-900">{item.name}</p>
                        <p className="font-mono text-[10px] text-charcoal-700">{item.sku}</p>
                      </div>
                      <Badge tone={group.tone}>{item.current_stock} on hand</Badge>
                    </div>
                  ))
                )}
              </div>
            </Panel>
          ))}
        </div>
      )}

      {tab === 'expiring' && (
        <Panel title="Products Expiring Within 30 Days">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2">SKU</th>
                  <th className="py-2">Product</th>
                  <th className="py-2">Stock</th>
                  <th className="py-2">Expiry Date</th>
                  <th className="py-2">Remaining</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {(summary?.expiring_soon_items || []).map((item: any) => (
                  <tr key={item.id}>
                    <td className="py-2 font-mono">{item.sku}</td>
                    <td className="py-2 font-medium">{item.name}</td>
                    <td className="py-2 font-mono">{item.current_stock}</td>
                    <td className="py-2">{item.expiry_date}</td>
                    <td className="py-2">
                      <Badge tone={item.days_until_expiry <= 5 ? 'danger' : 'amber'}>
                        {item.days_until_expiry} days
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      <Modal
        open={Boolean(moveModal)}
        onClose={() => setMoveModal(null)}
        title={
          moveModal === 'stock-in'
            ? 'Record Stock-In'
            : moveModal === 'stock-out'
              ? 'Record Stock-Out'
              : moveModal === 'adjust'
                ? 'Manual Stock Adjustment'
                : 'Physical Cycle Count Reconciliation'
        }
      >
        <form onSubmit={handleMovementSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium">Product</label>
            <select
              value={selectedProduct}
              onChange={(e) => setSelectedProduct(e.target.value)}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            >
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.sku}) — Current: {p.current_stock}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium">
              {moveModal === 'reconcile'
                ? 'Physical Counted Quantity'
                : moveModal === 'adjust'
                  ? 'Quantity Delta (+/-)'
                  : 'Quantity'}
            </label>
            <input
              type="number"
              required
              value={qtyValue}
              onChange={(e) => setQtyValue(e.target.value)}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium">Reference / Reason</label>
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="e.g. Damaged units, shelf audit, vendor drop-off"
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setMoveModal(null)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Commit to Ledger
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
