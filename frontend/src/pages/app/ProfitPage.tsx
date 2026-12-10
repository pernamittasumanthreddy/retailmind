import React, { useCallback, useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Info, Sliders } from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { formatCurrency, formatPercent } from '../../utils/format';
import { Badge, Button, LoadingState, Panel, StatTile } from '../../components/ui/Primitives';

export function ProfitPage() {
  const { activeStore } = useAuth();
  const [days, setDays] = useState(30);
  const [data, setData] = useState<any>(null);
  const [tierFilter, setTierFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  // What-If Scenario Simulator State
  const [simForm, setSimForm] = useState({
    product_id: '',
    price_change_percent: 5,
    discount_percent: 0,
    cost_change_percent: 0,
    demand_elasticity: -1.1,
    horizon_days: 30,
  });
  const [simResult, setSimResult] = useState<any>(null);

  const loadProfit = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/profit/summary/', { params: { days } });
      setData(res.data);
    } finally {
      setLoading(false);
    }
  }, [days, activeStore?.id]);

  useEffect(() => {
    loadProfit();
  }, [loadProfit]);

  const runSimulation = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const res = await api.post('/profit/what-if/', {
      ...simForm,
      product_id: simForm.product_id ? Number(simForm.product_id) : null,
    });
    setSimResult(res.data);
  };

  useEffect(() => {
    if (data) {
      runSimulation();
    }
  }, [data]);

  if (loading && !data) return <LoadingState label="Computing gross profit and product performance tiers..." />;

  const summary = data?.summary || {};
  const products = (data?.products || []).filter((p: any) => {
    if (tierFilter === 'all') return true;
    if (tierFilter === 'best_sellers') return p.is_best_seller;
    if (tierFilter === 'low_margin') return p.gross_margin_percent < 20;
    if (tierFilter === 'loss_making') return p.profit_tier === 'loss_making';
    return p.movement_class === tierFilter;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">
            Profit Intelligence &amp; Performance
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Gross Profit, Margins &amp; What-If Lab
          </h1>
        </div>
        <div className="flex gap-2">
          {[7, 30, 90].map((d) => (
            <Button key={d} size="sm" variant={days === d ? 'primary' : 'secondary'} onClick={() => setDays(d)}>
              Last {d} Days
            </Button>
          ))}
        </div>
      </div>

      {/* Explicit Accounting Separation Banner */}
      <div className="flex items-start gap-2.5 rounded-md border border-sand-300 bg-sand-100 px-4 py-3 text-xs text-charcoal-800">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-forest-700" />
        <span>{data?.accounting_note}</span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile label="Realized Revenue" value={formatCurrency(summary.revenue)} tone="forest" />
        <StatTile label="Cost of Goods Sold" value={formatCurrency(summary.cogs)} />
        <StatTile
          label="Realized Gross Profit"
          value={formatCurrency(summary.gross_profit)}
          hint={`Margin: ${formatPercent(summary.gross_margin_percent)}`}
          tone="forest"
        />
        <StatTile
          label="30-Day ML Expected Profit"
          value={formatCurrency(data?.forecast_profit?.expected_profit_30d)}
          hint={`Expected rev: ${formatCurrency(data?.forecast_profit?.expected_revenue_30d)}`}
          tone="terracotta"
        />
      </div>

      {/* Category Profit Chart & What-If Simulator */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Panel className="lg:col-span-6" title="Category Gross Profit & Margin">
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.category_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                <XAxis dataKey="category" tick={{ fontSize: 10, fill: '#49524D' }} />
                <YAxis tick={{ fontSize: 11, fill: '#49524D' }} />
                <Tooltip />
                <Bar dataKey="revenue" fill="#D6CCB4" name="Revenue" radius={[3, 3, 0, 0]} />
                <Bar dataKey="gross_profit" fill="#1B4332" name="Gross Profit" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel
          className="lg:col-span-6"
          title="What-If Price & Discount Simulator"
          subtitle="Non-destructive elasticity scenario modeling (does not modify store data)"
          actions={<Sliders className="h-4 w-4 text-terracotta-600" />}
        >
          <form onSubmit={runSimulation} className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium">Scope</label>
                <select
                  value={simForm.product_id}
                  onChange={(e) => setSimForm({ ...simForm, product_id: e.target.value })}
                  className="mt-1 w-full rounded border border-sand-300 bg-sand-50 px-2.5 py-1.5 text-xs"
                >
                  <option value="">Entire Store Catalog</option>
                  {(data?.products || []).map((p: any) => (
                    <option key={p.product_id} value={p.product_id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium">Price Change (%): {simForm.price_change_percent}%</label>
                <input
                  type="range"
                  min={-25}
                  max={25}
                  step={1}
                  value={simForm.price_change_percent}
                  onChange={(e) => setSimForm({ ...simForm, price_change_percent: Number(e.target.value) })}
                  className="mt-2 w-full accent-forest-700"
                />
              </div>
              <div>
                <label className="block text-xs font-medium">Promo Discount (%): {simForm.discount_percent}%</label>
                <input
                  type="range"
                  min={0}
                  max={40}
                  step={1}
                  value={simForm.discount_percent}
                  onChange={(e) => setSimForm({ ...simForm, discount_percent: Number(e.target.value) })}
                  className="mt-2 w-full accent-terracotta-600"
                />
              </div>
              <div>
                <label className="block text-xs font-medium">Supplier Cost Shift (%): {simForm.cost_change_percent}%</label>
                <input
                  type="range"
                  min={-15}
                  max={25}
                  step={1}
                  value={simForm.cost_change_percent}
                  onChange={(e) => setSimForm({ ...simForm, cost_change_percent: Number(e.target.value) })}
                  className="mt-2 w-full accent-forest-700"
                />
              </div>
            </div>
            <div className="flex justify-end">
              <Button type="submit" size="sm" variant="primary">
                Simulate Scenario
              </Button>
            </div>
          </form>

          {simResult && (
            <div className="mt-4 grid grid-cols-2 gap-3 rounded-md border border-sand-200 bg-sand-50 p-3.5 text-xs">
              <div>
                <p className="font-semibold text-charcoal-700">Baseline ({simResult.horizon_days}d)</p>
                <p className="mt-1">Revenue: {formatCurrency(simResult.baseline.projected_revenue)}</p>
                <p className="font-semibold text-charcoal-900">
                  Gross Profit: {formatCurrency(simResult.baseline.projected_gross_profit)} (
                  {formatPercent(simResult.baseline.gross_margin_percent)})
                </p>
              </div>
              <div>
                <p className="font-semibold text-terracotta-700">Scenario Outcome</p>
                <p className="mt-1">Revenue: {formatCurrency(simResult.scenario.projected_revenue)}</p>
                <p className="font-semibold text-forest-700">
                  Gross Profit: {formatCurrency(simResult.scenario.projected_gross_profit)} (
                  {formatPercent(simResult.scenario.gross_margin_percent)})
                </p>
                <p className="mt-0.5 font-mono text-[11px]">
                  Delta GP: {simResult.delta.gross_profit >= 0 ? '+' : ''}
                  {formatCurrency(simResult.delta.gross_profit)}
                </p>
              </div>
            </div>
          )}
        </Panel>
      </div>

      {/* Product Profitability & Velocity Classification Table */}
      <Panel
        title="Product Profitability & Movement Classification"
        actions={
          <div className="flex flex-wrap gap-1.5">
            {[
              ['all', 'All'],
              ['best_sellers', 'Best Sellers'],
              ['fast_moving', 'Fast Moving'],
              ['slow_moving', 'Slow Moving'],
              ['low_margin', 'Low Margin (<20%)'],
              ['loss_making', 'Loss Making'],
            ].map(([val, label]) => (
              <Button
                key={val}
                size="sm"
                variant={tierFilter === val ? 'primary' : 'secondary'}
                onClick={() => setTierFilter(val)}
              >
                {label}
              </Button>
            ))}
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-sand-200 text-charcoal-700">
                <th className="py-2 font-semibold">SKU / Product</th>
                <th className="py-2 text-right font-semibold">Units</th>
                <th className="py-2 text-right font-semibold">Revenue</th>
                <th className="py-2 text-right font-semibold">COGS</th>
                <th className="py-2 text-right font-semibold">Gross Profit</th>
                <th className="py-2 text-right font-semibold">Margin</th>
                <th className="py-2 font-semibold">Velocity</th>
                <th className="py-2 font-semibold">Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand-100">
              {products.map((p: any) => (
                <tr key={p.product_id}>
                  <td className="py-2.5">
                    <span className="font-medium text-charcoal-900">{p.name}</span>
                    {p.is_best_seller && (
                      <Badge tone="forest" className="ml-2">
                        Best Seller
                      </Badge>
                    )}
                    <p className="font-mono text-[10px] text-charcoal-700">
                      {p.sku} &bull; {p.category}
                    </p>
                  </td>
                  <td className="py-2.5 text-right font-mono">{p.units_sold}</td>
                  <td className="py-2.5 text-right tabular-nums">{formatCurrency(p.revenue)}</td>
                  <td className="py-2.5 text-right tabular-nums text-charcoal-700">{formatCurrency(p.cogs)}</td>
                  <td className="py-2.5 text-right tabular-nums font-semibold text-forest-700">
                    {formatCurrency(p.gross_profit)}
                  </td>
                  <td className="py-2.5 text-right tabular-nums">{formatPercent(p.gross_margin_percent)}</td>
                  <td className="py-2.5">
                    <Badge tone={p.movement_class === 'fast_moving' ? 'forest' : p.movement_class === 'slow_moving' ? 'amber' : 'neutral'}>
                      {p.movement_class.replace(/_/g, ' ')}
                    </Badge>
                  </td>
                  <td className="py-2.5">
                    <Badge tone={p.profit_tier === 'high_profit' ? 'forest' : p.profit_tier === 'loss_making' ? 'danger' : 'amber'}>
                      {p.profit_tier.replace(/_/g, ' ')}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
