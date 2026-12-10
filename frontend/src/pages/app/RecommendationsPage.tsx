import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, Sliders } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { InventoryRecommendation } from '../../types';
import { formatCurrency } from '../../utils/format';
import { Badge, Button, LoadingState, Panel, StatTile } from '../../components/ui/Primitives';

export function RecommendationsPage() {
  const { activeStore } = useAuth();
  const { pushToast } = useToast();

  const [items, setItems] = useState<InventoryRecommendation[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const [simCoverage, setSimCoverage] = useState(14);
  const [simSafety, setSimSafety] = useState(0.5);
  const [simLeadOverride, setSimLeadOverride] = useState('');
  const [simSummary, setSimSummary] = useState<any>(null);

  const loadRecommendations = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/recommendations/', {
        params: { status: statusFilter || undefined, page_size: 100 },
      });
      setItems(res.data.results || res.data);
    } finally {
      setLoading(false);
    }
  }, [statusFilter, activeStore?.id]);

  useEffect(() => {
    loadRecommendations();
  }, [loadRecommendations]);

  const handleRegenerate = async () => {
    setGenerating(true);
    try {
      await api.post('/recommendations/generate/', {
        coverage_days: simCoverage,
        safety_factor: simSafety,
      });
      pushToast('Smart inventory recommendations refreshed', 'success');
      loadRecommendations();
    } catch (err) {
      pushToast('Failed to generate recommendations', 'error', extractErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.post('/recommendations/simulate/', {
      coverage_days: simCoverage,
      safety_factor: simSafety,
      lead_time_days: simLeadOverride ? Number(simLeadOverride) : null,
    });
    setSimSummary(res.data);
  };

  if (loading && items.length === 0) return <LoadingState label="Evaluating stock buffers and reorder points..." />;

  const reorderCount = items.filter((i) => i.status === 'reorder_now' || i.status === 'stockout_warning').length;
  const totalCapital = items.reduce((s, i) => s + i.estimated_reorder_cost, 0);
  const totalUnits = items.reduce((s, i) => s + i.suggested_reorder_qty, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Smart Replenishment</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Reorder Recommendations &amp; Policy Simulator
          </h1>
        </div>
        <Button size="sm" variant="primary" disabled={generating} onClick={handleRegenerate}>
          <RefreshCw className={`h-3.5 w-3.5 ${generating ? 'animate-spin' : ''}`} />
          {generating ? 'Recalculating...' : 'Recalculate Recommendations'}
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <StatTile label="SKUs Requiring Action" value={reorderCount} hint="Reorder now or stockout warning" tone="terracotta" />
        <StatTile label="Total Suggested Units" value={totalUnits} hint="Pending POs already subtracted" tone="forest" />
        <StatTile label="Estimated Reorder Capital" value={formatCurrency(totalCapital)} hint="At current purchase cost" />
      </div>

      {/* Reorder Policy Simulator */}
      <Panel
        title="Reorder Policy Simulator"
        subtitle="Test coverage days, safety stock buffer, and supplier lead-time shocks"
        actions={<Sliders className="h-4 w-4 text-forest-700" />}
      >
        <form onSubmit={handleSimulate} className="grid items-end gap-4 sm:grid-cols-4">
          <div>
            <label className="block text-xs font-medium">Target Coverage Days</label>
            <input
              type="number"
              min={3}
              max={60}
              value={simCoverage}
              onChange={(e) => setSimCoverage(Number(e.target.value))}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium">Safety Factor (0.1–2.0)</label>
            <input
              type="number"
              step="0.1"
              min={0.1}
              max={2.0}
              value={simSafety}
              onChange={(e) => setSimSafety(Number(e.target.value))}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium">Lead Time Override (Days)</label>
            <input
              type="number"
              min={1}
              max={45}
              placeholder="Use supplier default"
              value={simLeadOverride}
              onChange={(e) => setSimLeadOverride(e.target.value)}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <Button type="submit" variant="accent" size="md">
            Run Simulation
          </Button>
        </form>
        {simSummary && (
          <div className="mt-4 flex flex-wrap gap-6 rounded-md bg-sand-50 px-4 py-3 text-xs">
            <span>
              Simulated Units to Order:{' '}
              <strong className="font-mono text-charcoal-900">{simSummary.summary.total_units_to_order}</strong>
            </span>
            <span>
              Simulated Purchase Capital:{' '}
              <strong className="font-mono text-forest-700">
                {formatCurrency(simSummary.summary.total_capital_required)}
              </strong>
            </span>
            <span>
              SKUs Triggered:{' '}
              <strong className="font-mono text-terracotta-700">{simSummary.summary.skus_needing_reorder}</strong>
            </span>
          </div>
        )}
      </Panel>

      {/* Recommendations Table */}
      <Panel
        title="SKU-Level Recommendations"
        actions={
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded border border-sand-300 bg-sand-50 px-3 py-1 text-xs"
          >
            <option value="">All Statuses</option>
            <option value="stockout_warning">Potential Stockout Warning</option>
            <option value="reorder_now">Reorder Now</option>
            <option value="excess_inventory">Excess Inventory</option>
            <option value="slow_moving">Slow-Moving Inventory</option>
            <option value="maintain">Maintain Current Stock</option>
          </select>
        }
      >
        <div className="space-y-3">
          {items.map((item) => (
            <div key={item.id} className="rounded-md border border-sand-200 p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-charcoal-900">{item.product_name}</span>
                    <span className="font-mono text-xs text-charcoal-700">{item.sku}</span>
                    <Badge
                      tone={
                        item.status === 'stockout_warning'
                          ? 'danger'
                          : item.status === 'reorder_now'
                            ? 'terracotta'
                            : item.status === 'excess_inventory' || item.status === 'slow_moving'
                              ? 'amber'
                              : 'forest'
                      }
                    >
                      {item.status.replace(/_/g, ' ')}
                    </Badge>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-charcoal-700">{item.explanation}</p>
                </div>

                <div className="flex items-center gap-5 text-right text-xs">
                  <div>
                    <p className="text-charcoal-700">On Hand / Pending</p>
                    <p className="font-mono font-semibold">
                      {item.current_stock} / {item.pending_purchase_qty}
                    </p>
                  </div>
                  <div>
                    <p className="text-charcoal-700">Reorder Point</p>
                    <p className="font-mono font-semibold">{item.reorder_point}</p>
                  </div>
                  <div>
                    <p className="text-charcoal-700">Suggested Reorder</p>
                    <p className="font-mono text-base font-bold text-forest-700">{item.suggested_reorder_qty}</p>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}
