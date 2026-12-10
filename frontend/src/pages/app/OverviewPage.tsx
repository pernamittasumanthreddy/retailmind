import React, { useCallback, useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, ArrowUpRight, Boxes, DollarSign, PackageX, ShoppingBag, Store } from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { formatCurrency, formatNumber, formatPercent } from '../../utils/format';
import { Badge, Button, LoadingState, Panel, StatTile } from '../../components/ui/Primitives';

export function OverviewPage() {
  const { activeStore } = useAuth();
  const [range, setRange] = useState<'today' | '7d' | '30d' | '90d' | 'custom'>('30d');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [data, setData] = useState<any>(null);
  const [storeComp, setStoreComp] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { range };
      if (range === 'custom' && startDate && endDate) {
        params.start_date = startDate;
        params.end_date = endDate;
      }
      const [ovRes, compRes] = await Promise.all([
        api.get('/sales/overview/', { params }),
        api.get('/stores/compare/', { params: { days: range === '7d' ? 7 : range === '90d' ? 90 : 30 } }),
      ]);
      setData(ovRes.data);
      setStoreComp(compRes.data.stores || []);
    } finally {
      setLoading(false);
    }
  }, [range, startDate, endDate, activeStore?.id]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  if (loading && !data) {
    return <LoadingState label="Calculating store overview from ledger..." />;
  }

  const kpis = data?.kpis || {};
  const currency = data?.store?.currency_symbol || '$';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Business Overview</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            {data?.store?.name || activeStore?.name || 'Store Performance'}
          </h1>
          <p className="mt-0.5 text-xs text-charcoal-700">
            Live database metrics from {data?.start_date} to {data?.end_date}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(['today', '7d', '30d', '90d', 'custom'] as const).map((r) => (
            <Button
              key={r}
              size="sm"
              variant={range === r ? 'primary' : 'secondary'}
              onClick={() => setRange(r)}
            >
              {r === 'today' ? 'Today' : r === 'custom' ? 'Custom' : `Last ${r}`}
            </Button>
          ))}
          {range === 'custom' && (
            <div className="flex items-center gap-2">
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="rounded border border-sand-300 bg-white px-2 py-1 text-xs"
              />
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="rounded border border-sand-300 bg-white px-2 py-1 text-xs"
              />
              <Button size="sm" variant="accent" onClick={loadOverview}>
                Apply
              </Button>
            </div>
          )}
        </div>
      </div>

      {/* Primary KPI Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile
          label="Total Revenue"
          value={formatCurrency(kpis.total_revenue, currency)}
          hint={`${formatNumber(kpis.total_orders)} orders (${formatNumber(kpis.total_units_sold)} units)`}
          icon={<ShoppingBag className="h-4 w-4" />}
          tone="forest"
        />
        <StatTile
          label="Gross Profit"
          value={formatCurrency(kpis.gross_profit, currency)}
          hint={`Gross margin: ${formatPercent(kpis.gross_profit_margin)}`}
          icon={<DollarSign className="h-4 w-4" />}
          tone="forest"
        />
        <StatTile
          label="Inventory Valuation"
          value={formatCurrency(kpis.total_inventory_value, currency)}
          hint={`${formatNumber(kpis.total_products)} active SKUs`}
          icon={<Boxes className="h-4 w-4" />}
        />
        <StatTile
          label="Stock Risk Alerts"
          value={`${kpis.low_stock_products || 0} Low / ${kpis.out_of_stock_products || 0} Out`}
          hint="Immediate replenishment watch"
          icon={kpis.out_of_stock_products > 0 ? <PackageX className="h-4 w-4 text-red-600" /> : <AlertTriangle className="h-4 w-4" />}
          tone={kpis.out_of_stock_products > 0 ? 'danger' : 'terracotta'}
        />
      </div>

      {/* Charts Grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Panel
          className="lg:col-span-7"
          title="Daily Sales & Gross Profit Trend"
          subtitle="Aggregated directly from completed sales orders"
        >
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.daily_sales_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#49524D' }} />
                <YAxis tick={{ fontSize: 11, fill: '#49524D' }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  stroke="#1B4332"
                  fill="#1B4332"
                  fillOpacity={0.14}
                  strokeWidth={2}
                  name="Revenue"
                />
                <Area
                  type="monotone"
                  dataKey="gross_profit"
                  stroke="#C86432"
                  fill="#C86432"
                  fillOpacity={0.12}
                  strokeWidth={2}
                  name="Gross Profit"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel
          className="lg:col-span-5"
          title="Category-Wise Revenue"
          subtitle="Contribution by department in selected window"
        >
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.category_performance || []} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#49524D' }} />
                <YAxis dataKey="category" type="category" width={115} tick={{ fontSize: 11, fill: '#49524D' }} />
                <Tooltip />
                <Bar dataKey="revenue" fill="#1B4332" radius={[0, 4, 4, 0]} name="Revenue" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>

      {/* Monthly Revenue Trend & Multi-Store Comparison */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Panel className="lg:col-span-6" title="Monthly Revenue & COGS Trajectory">
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.monthly_revenue_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#49524D' }} />
                <YAxis tick={{ fontSize: 11, fill: '#49524D' }} />
                <Tooltip />
                <Bar dataKey="revenue" fill="#1B4332" name="Revenue" radius={[3, 3, 0, 0]} />
                <Bar dataKey="cogs" fill="#D6CCB4" name="COGS" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel
          className="lg:col-span-6"
          title="Multi-Store Comparison"
          subtitle="Side-by-side performance across assigned retail locations"
          actions={<Store className="h-4 w-4 text-forest-700" />}
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2 font-semibold">Store</th>
                  <th className="py-2 font-semibold">Revenue</th>
                  <th className="py-2 font-semibold">Gross Profit</th>
                  <th className="py-2 font-semibold">Margin</th>
                  <th className="py-2 font-semibold">Stock Alerts</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {storeComp.map((s) => (
                  <tr key={s.store_id}>
                    <td className="py-2.5 font-medium text-charcoal-900">
                      {s.store_name}
                      <span className="ml-1.5 font-mono text-[10px] text-charcoal-700">{s.store_code}</span>
                    </td>
                    <td className="py-2.5 tabular-nums">{formatCurrency(s.revenue, currency)}</td>
                    <td className="py-2.5 tabular-nums font-medium text-forest-700">
                      {formatCurrency(s.gross_profit, currency)}
                    </td>
                    <td className="py-2.5 tabular-nums">{formatPercent(s.gross_margin_percent)}</td>
                    <td className="py-2.5">
                      <Badge tone={s.out_of_stock_count > 0 ? 'danger' : 'amber'}>
                        {s.low_stock_count} low / {s.out_of_stock_count} out
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>

      {/* Best Selling vs Slow Moving Tables */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Best-Selling Products" subtitle="Top units sold in selected period">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2">Product</th>
                  <th className="py-2 text-right">Units</th>
                  <th className="py-2 text-right">Revenue</th>
                  <th className="py-2 text-right">Gross Profit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {(data?.best_selling_products || []).map((p: any) => (
                  <tr key={p.id}>
                    <td className="py-2">
                      <span className="font-medium text-charcoal-900">{p.name}</span>
                      <span className="ml-2 font-mono text-[10px] text-charcoal-700">{p.sku}</span>
                    </td>
                    <td className="py-2 text-right font-mono">{p.units_sold}</td>
                    <td className="py-2 text-right tabular-nums">{formatCurrency(p.revenue, currency)}</td>
                    <td className="py-2 text-right tabular-nums text-forest-700">
                      <span className="inline-flex items-center gap-0.5">
                        {formatCurrency(p.gross_profit, currency)}
                        <ArrowUpRight className="h-3 w-3" />
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel title="Slow-Moving Products" subtitle="Lowest unit velocity with capital tied up in stock">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2">Product</th>
                  <th className="py-2 text-right">Units Sold</th>
                  <th className="py-2 text-right">On Hand</th>
                  <th className="py-2 text-right">Category</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {(data?.slow_moving_products || []).map((p: any) => (
                  <tr key={p.id}>
                    <td className="py-2">
                      <span className="font-medium text-charcoal-900">{p.name}</span>
                      <span className="ml-2 font-mono text-[10px] text-charcoal-700">{p.sku}</span>
                    </td>
                    <td className="py-2 text-right font-mono">{p.units_sold}</td>
                    <td className="py-2 text-right font-mono">{p.current_stock}</td>
                    <td className="py-2 text-right text-charcoal-700">{p.category}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </div>
  );
}
