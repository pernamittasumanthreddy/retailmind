import React, { useCallback, useEffect, useState } from 'react';
import { Download, FileText, Plus, Trash2 } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { Product, Sale } from '../../types';
import { formatCurrency, formatDateTime, formatPercent } from '../../utils/format';
import { Badge, Button, LoadingState, Modal, Panel } from '../../components/ui/Primitives';

export function SalesPage() {
  const { activeStore, user } = useAuth();
  const { pushToast } = useToast();
  const canCreateSale = user?.role_code !== 'inventory_manager';

  const [sales, setSales] = useState<Sale[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const [posOpen, setPosOpen] = useState(false);
  const [customerName, setCustomerName] = useState('Walk-in Customer');
  const [paymentMethod, setPaymentMethod] = useState<'card' | 'cash' | 'upi' | 'bank_transfer'>('card');
  const [orderDiscount, setOrderDiscount] = useState('0');
  const [cartLines, setCartLines] = useState<Array<{ product: string; quantity: number }>>([
    { product: '', quantity: 1 },
  ]);

  const [invoiceSale, setInvoiceSale] = useState<Sale | null>(null);

  const loadSales = useCallback(async () => {
    setLoading(true);
    try {
      const [salesRes, prodRes] = await Promise.all([
        api.get('/sales/', {
          params: {
            start_date: startDate || undefined,
            end_date: endDate || undefined,
          },
        }),
        api.get('/products/', { params: { page_size: 100 } }),
      ]);
      setSales(salesRes.data.results || salesRes.data);
      const pList = prodRes.data.results || prodRes.data;
      setProducts(pList);
      if (pList.length > 0) {
        setCartLines((prev) =>
          prev.map((line) => (line.product ? line : { ...line, product: String(pList[0].id) })),
        );
      }
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, activeStore?.id]);

  useEffect(() => {
    loadSales();
  }, [loadSales]);

  const handleCreateSale = async (e: React.FormEvent) => {
    e.preventDefault();
    const validItems = cartLines
      .filter((l) => l.product && l.quantity > 0)
      .map((l) => ({ product: Number(l.product), quantity: Number(l.quantity) }));
    if (validItems.length === 0) return;

    try {
      const res = await api.post<Sale>('/sales/', {
        customer_name: customerName,
        payment_method: paymentMethod,
        discount_amount: orderDiscount || '0',
        items: validItems,
      });
      pushToast(`Sale ${res.data.invoice_number} recorded`, 'success');
      setPosOpen(false);
      setCartLines([{ product: products[0]?.id ? String(products[0].id) : '', quantity: 1 }]);
      loadSales();
    } catch (err) {
      pushToast('Sale checkout failed', 'error', extractErrorMessage(err));
    }
  };

  const handleDownloadInvoicePdf = async (sale: Sale) => {
    const res = await api.get(`/sales/${sale.id}/invoice/`, {
      params: { export: 'pdf' },
      responseType: 'blob',
    });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${sale.invoice_number}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExportSalesCsv = async () => {
    const res = await api.get('/sales/export-csv/', { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'retailmind_sales.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const estimatedSubtotal = cartLines.reduce((acc, line) => {
    const p = products.find((x) => x.id === Number(line.product));
    return acc + (p ? Number(p.selling_price) * line.quantity : 0);
  }, 0);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Sales &amp; Invoices</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">Orders, COGS &amp; Gross Profit</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded border border-sand-300 bg-white px-2.5 py-1.5 text-xs"
          />
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded border border-sand-300 bg-white px-2.5 py-1.5 text-xs"
          />
          <Button variant="secondary" size="sm" onClick={handleExportSalesCsv}>
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </Button>
          {canCreateSale && (
            <Button variant="primary" size="sm" onClick={() => setPosOpen(true)}>
              <Plus className="h-3.5 w-3.5" />
              New Sale Order
            </Button>
          )}
        </div>
      </div>

      {loading ? (
        <LoadingState />
      ) : (
        <Panel>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2 font-semibold">Invoice #</th>
                  <th className="py-2 font-semibold">Date</th>
                  <th className="py-2 font-semibold">Customer</th>
                  <th className="py-2 text-right font-semibold">Revenue</th>
                  <th className="py-2 text-right font-semibold">COGS</th>
                  <th className="py-2 text-right font-semibold">Gross Profit</th>
                  <th className="py-2 text-right font-semibold">Margin</th>
                  <th className="py-2 font-semibold">Payment</th>
                  <th className="py-2 text-right font-semibold">Invoice</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {sales.map((s) => (
                  <tr key={s.id} className="hover:bg-sand-50">
                    <td className="py-2.5 font-mono font-medium text-charcoal-900">{s.invoice_number}</td>
                    <td className="py-2.5 text-charcoal-700">{formatDateTime(s.sold_at)}</td>
                    <td className="py-2.5">{s.customer_name}</td>
                    <td className="py-2.5 text-right tabular-nums font-medium">{formatCurrency(s.total_amount)}</td>
                    <td className="py-2.5 text-right tabular-nums text-charcoal-700">{formatCurrency(s.total_cogs)}</td>
                    <td className="py-2.5 text-right tabular-nums font-semibold text-forest-700">
                      {formatCurrency(s.gross_profit)}
                    </td>
                    <td className="py-2.5 text-right tabular-nums">{formatPercent(s.gross_margin_percent)}</td>
                    <td className="py-2.5">
                      <Badge tone={s.payment_status === 'paid' ? 'forest' : 'amber'}>{s.payment_status}</Badge>
                    </td>
                    <td className="py-2.5 text-right">
                      <Button size="sm" variant="ghost" onClick={() => setInvoiceSale(s)}>
                        <FileText className="h-3.5 w-3.5" />
                        View
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {/* New Sale Order Modal */}
      <Modal open={posOpen} onClose={() => setPosOpen(false)} title="Create Sales Order" maxWidth="max-w-2xl">
        <form onSubmit={handleCreateSale} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-medium">Customer Name</label>
              <input
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Payment Method</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value as any)}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              >
                <option value="card">Card</option>
                <option value="cash">Cash</option>
                <option value="upi">Digital / UPI</option>
                <option value="bank_transfer">Bank Transfer</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium">Order Discount ($)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={orderDiscount}
                onChange={(e) => setOrderDiscount(e.target.value)}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-charcoal-800">Order Line Items</span>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() =>
                  setCartLines([...cartLines, { product: products[0]?.id ? String(products[0].id) : '', quantity: 1 }])
                }
              >
                + Add Item
              </Button>
            </div>
            {cartLines.map((line, idx) => (
              <div key={idx} className="flex items-center gap-2">
                <select
                  value={line.product}
                  onChange={(e) => {
                    const copy = [...cartLines];
                    copy[idx].product = e.target.value;
                    setCartLines(copy);
                  }}
                  className="flex-1 rounded border border-sand-300 px-3 py-1.5 text-sm"
                >
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.sku}) — {formatCurrency(p.selling_price)} [Stock: {p.current_stock}]
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min={1}
                  value={line.quantity}
                  onChange={(e) => {
                    const copy = [...cartLines];
                    copy[idx].quantity = Number(e.target.value);
                    setCartLines(copy);
                  }}
                  className="w-20 rounded border border-sand-300 px-2.5 py-1.5 text-sm"
                />
                {cartLines.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setCartLines(cartLines.filter((_, i) => i !== idx))}
                    className="rounded p-1.5 text-red-700 hover:bg-red-50"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="flex items-center justify-between rounded-md bg-sand-50 px-4 py-3 text-sm">
            <span className="text-charcoal-700">Estimated Net Total</span>
            <span className="font-mono text-lg font-bold text-forest-800">
              {formatCurrency(Math.max(0, estimatedSubtotal - Number(orderDiscount || 0)))}
            </span>
          </div>

          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setPosOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Complete Sale &amp; Deduct Stock
            </Button>
          </div>
        </form>
      </Modal>

      {/* Invoice Detail Modal */}
      <Modal
        open={Boolean(invoiceSale)}
        onClose={() => setInvoiceSale(null)}
        title={`Invoice ${invoiceSale?.invoice_number || ''}`}
        maxWidth="max-w-2xl"
      >
        {invoiceSale && (
          <div className="space-y-4 text-xs">
            <div className="flex flex-wrap justify-between gap-2 border-b border-sand-200 pb-3">
              <div>
                <p className="font-semibold text-charcoal-900">{invoiceSale.store_name}</p>
                <p className="text-charcoal-700">Customer: {invoiceSale.customer_name}</p>
              </div>
              <div className="text-right">
                <p className="text-charcoal-700">Date: {formatDateTime(invoiceSale.sold_at)}</p>
                <p className="font-medium capitalize">
                  {invoiceSale.payment_status} ({invoiceSale.payment_method})
                </p>
              </div>
            </div>
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-1.5">Product</th>
                  <th className="py-1.5 text-right">Qty</th>
                  <th className="py-1.5 text-right">Price</th>
                  <th className="py-1.5 text-right">Line Total</th>
                  <th className="py-1.5 text-right">Profit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {invoiceSale.items.map((item) => (
                  <tr key={item.id}>
                    <td className="py-2">{item.product_name}</td>
                    <td className="py-2 text-right font-mono">{item.quantity}</td>
                    <td className="py-2 text-right tabular-nums">{formatCurrency(item.unit_selling_price)}</td>
                    <td className="py-2 text-right tabular-nums">{formatCurrency(item.line_subtotal)}</td>
                    <td className="py-2 text-right tabular-nums text-forest-700">
                      {formatCurrency(item.line_profit)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="flex items-center justify-between border-t border-sand-200 pt-3">
              <div className="space-y-0.5 text-charcoal-700">
                <p>COGS: {formatCurrency(invoiceSale.total_cogs)}</p>
                <p className="font-semibold text-forest-700">
                  Gross Profit: {formatCurrency(invoiceSale.gross_profit)} ({formatPercent(invoiceSale.gross_margin_percent)})
                </p>
              </div>
              <Button size="sm" variant="primary" onClick={() => handleDownloadInvoicePdf(invoiceSale)}>
                <Download className="h-3.5 w-3.5" />
                Download PDF Invoice
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
