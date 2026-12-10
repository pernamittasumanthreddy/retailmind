import React, { useCallback, useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CheckCircle2, Cpu, Play, Sparkles } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { MLModelVersion } from '../../types';
import { formatCurrency, formatNumber } from '../../utils/format';
import { Badge, Button, LoadingState, Panel, StatTile } from '../../components/ui/Primitives';

export function ForecastingPage() {
  const { activeStore, user } = useAuth();
  const { pushToast } = useToast();
  const canTrain = user?.role_code !== 'inventory_manager';

  const [models, setModels] = useState<MLModelVersion[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [seasonal, setSeasonal] = useState<any>(null);
  const [horizon, setHorizon] = useState<7 | 30>(30);
  const [selectedProductKey, setSelectedProductKey] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [generating, setGenerating] = useState(false);

  const loadForecasts = useCallback(async () => {
    setLoading(true);
    try {
      const [modRes, sumRes, seasRes] = await Promise.all([
        api.get('/forecasting/models/'),
        api.get('/forecasting/summary/', {
          params: {
            horizon,
            product_key: selectedProductKey || undefined,
            category: selectedCategory || undefined,
          },
        }),
        api.get('/forecasting/seasonal-analysis/'),
      ]);
      setModels(modRes.data.results || modRes.data);
      setSummary(sumRes.data);
      setSeasonal(seasRes.data);
    } finally {
      setLoading(false);
    }
  }, [horizon, selectedProductKey, selectedCategory, activeStore?.id]);

  useEffect(() => {
    loadForecasts();
  }, [loadForecasts]);

  const handleTrainModels = async () => {
    setTraining(true);
    try {
      await api.post('/forecasting/train/');
      await api.post('/forecasting/predict/', { horizon_days: 30 });
      pushToast('Trained 4 local Scikit-learn regressors & refreshed 30-day forecasts', 'success');
      loadForecasts();
    } catch (err) {
      pushToast('Training failed', 'error', extractErrorMessage(err));
    } finally {
      setTraining(false);
    }
  };

  const handleGeneratePredictions = async () => {
    setGenerating(true);
    try {
      await api.post('/forecasting/predict/', { horizon_days: 30 });
      pushToast('Generated updated 30-day demand predictions', 'success');
      loadForecasts();
    } catch (err) {
      pushToast('Prediction failed', 'error', extractErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleActivateModel = async (id: number) => {
    try {
      await api.post(`/forecasting/models/${id}/activate/`);
      await api.post('/forecasting/predict/', { horizon_days: 30 });
      pushToast('Activated model and regenerated predictions', 'success');
      loadForecasts();
    } catch (err) {
      pushToast('Failed to activate model', 'error', extractErrorMessage(err));
    }
  };

  if (loading && !summary) return <LoadingState label="Loading local ML models and demand forecasts..." />;

  const activeModel: MLModelVersion | null = summary?.active_model || null;
  const regressors = models.filter((m) => m.algorithm !== 'movement_classifier').slice(0, 8);
  const categories = Array.from(new Set((summary?.category_forecasts || []).map((c: any) => c.category_name)));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">
            Local Scikit-Learn Pipeline
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Demand Forecasting &amp; Model Benchmark
          </h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            variant={horizon === 7 ? 'primary' : 'secondary'}
            onClick={() => setHorizon(7)}
          >
            Next 7 Days
          </Button>
          <Button
            size="sm"
            variant={horizon === 30 ? 'primary' : 'secondary'}
            onClick={() => setHorizon(30)}
          >
            Next 30 Days
          </Button>
          <Button size="sm" variant="secondary" disabled={generating} onClick={handleGeneratePredictions}>
            <Sparkles className="h-3.5 w-3.5" />
            {generating ? 'Forecasting...' : 'Refresh Forecasts'}
          </Button>
          {canTrain && (
            <Button size="sm" variant="accent" disabled={training} onClick={handleTrainModels}>
              <Play className="h-3.5 w-3.5" />
              {training ? 'Training Local Models...' : 'Train All 4 Models'}
            </Button>
          )}
        </div>
      </div>

      {/* Active Model Metrics */}
      {activeModel && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatTile
            label="Active Regressor"
            value={activeModel.model_name}
            hint={`Version ${activeModel.version_tag} (${activeModel.training_rows} train / ${activeModel.test_rows} test rows)`}
            icon={<Cpu className="h-4 w-4" />}
            tone="forest"
          />
          <StatTile
            label="MAE / RMSE"
            value={`${activeModel.mae.toFixed(2)} / ${activeModel.rmse.toFixed(2)}`}
            hint="Time-aware out-of-sample error (units/day)"
          />
          <StatTile
            label="WAPE Error"
            value={`${activeModel.wape.toFixed(1)}%`}
            hint="Weighted Absolute Percentage Error"
            tone="terracotta"
          />
          <StatTile
            label="R² Score"
            value={activeModel.r2_score.toFixed(3)}
            hint="Explained variance on out-of-time test window"
          />
        </div>
      )}

      {/* Filter Bar */}
      <Panel>
        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-medium text-charcoal-700">Filter by Product</label>
            <select
              value={selectedProductKey}
              onChange={(e) => setSelectedProductKey(e.target.value)}
              className="mt-1 w-full rounded border border-sand-300 bg-sand-50 px-3 py-1.5 text-sm"
            >
              <option value="">All Store Products</option>
              {(summary?.product_forecasts || []).map((pf: any) => (
                <option key={pf.product_key} value={pf.product_key}>
                  {pf.product_name} ({pf.product_key})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700">Filter by Category</label>
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="mt-1 w-full rounded border border-sand-300 bg-sand-50 px-3 py-1.5 text-sm"
            >
              <option value="">All Categories</option>
              {categories.map((cat: any) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>
        </div>
      </Panel>

      {/* Forecast & Actual vs Predicted Charts */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Panel
          className="lg:col-span-7"
          title={`Projected Demand (${horizon}-Day Horizon)`}
          subtitle="Includes empirical 10th–90th percentile out-of-sample residual interval"
        >
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary?.daily_forecast || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#49524D' }} />
                <YAxis tick={{ fontSize: 11, fill: '#49524D' }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="upper_bound"
                  stroke="none"
                  fill="#B8D3C3"
                  fillOpacity={0.35}
                  name="Upper Residual Bound"
                />
                <Area
                  type="monotone"
                  dataKey="predicted_quantity"
                  stroke="#1B4332"
                  fill="#1B4332"
                  fillOpacity={0.14}
                  strokeWidth={2}
                  name="Predicted Units"
                />
                <Area
                  type="monotone"
                  dataKey="lower_bound"
                  stroke="none"
                  fill="#FAF8F4"
                  fillOpacity={0.85}
                  name="Lower Residual Bound"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel
          className="lg:col-span-5"
          title="Actual vs. Predicted (Time-Aware Test Split)"
          subtitle="Chronological out-of-sample validation curve"
        >
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={summary?.actual_vs_predicted || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#49524D' }} />
                <YAxis tick={{ fontSize: 11, fill: '#49524D' }} />
                <Tooltip />
                <Line type="monotone" dataKey="actual" stroke="#C86432" strokeWidth={2} dot={false} name="Actual" />
                <Line
                  type="monotone"
                  dataKey="predicted"
                  stroke="#1B4332"
                  strokeWidth={2}
                  dot={false}
                  name="Predicted"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>

      {/* Model Comparison Table */}
      <Panel
        title="Trained Model Versions & Evaluation Metrics"
        subtitle="Models persisted locally via Joblib; click Activate to switch forecast generator"
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-sand-200 text-charcoal-700">
                <th className="py-2 font-semibold">Model</th>
                <th className="py-2 font-semibold">Version</th>
                <th className="py-2 text-right font-semibold">MAE</th>
                <th className="py-2 text-right font-semibold">RMSE</th>
                <th className="py-2 text-right font-semibold">R²</th>
                <th className="py-2 text-right font-semibold">WAPE</th>
                <th className="py-2 font-semibold">Status</th>
                <th className="py-2 text-right font-semibold">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand-100">
              {regressors.map((m) => (
                <tr key={m.id}>
                  <td className="py-2.5 font-medium text-charcoal-900">{m.model_name}</td>
                  <td className="py-2.5 font-mono text-charcoal-700">{m.version_tag}</td>
                  <td className="py-2.5 text-right font-mono">{m.mae.toFixed(3)}</td>
                  <td className="py-2.5 text-right font-mono">{m.rmse.toFixed(3)}</td>
                  <td className="py-2.5 text-right font-mono">{m.r2_score.toFixed(3)}</td>
                  <td className="py-2.5 text-right font-mono">{m.wape.toFixed(1)}%</td>
                  <td className="py-2.5">
                    {m.is_active ? (
                      <Badge tone="forest">
                        <CheckCircle2 className="mr-1 h-3 w-3" /> Active
                      </Badge>
                    ) : (
                      <Badge tone="neutral">Standby</Badge>
                    )}
                  </td>
                  <td className="py-2.5 text-right">
                    {!m.is_active && (
                      <Button size="sm" variant="secondary" onClick={() => handleActivateModel(m.id)}>
                        Activate
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      {/* Product-Wise Forecast & Seasonal Patterns */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Panel className="lg:col-span-7" title={`Product-Wise Demand (${horizon}-Day Total)`}>
          <div className="max-h-80 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2">Product</th>
                  <th className="py-2 text-right">Stock</th>
                  <th className="py-2 text-right">Forecast Units</th>
                  <th className="py-2 text-right">Q10–Q90 Band</th>
                  <th className="py-2 text-right">Expected Rev</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {(summary?.product_forecasts || []).map((pf: any) => (
                  <tr key={pf.product_key}>
                    <td className="py-2">
                      <p className="font-medium text-charcoal-900">{pf.product_name}</p>
                      <p className="font-mono text-[10px] text-charcoal-700">{pf.product_key}</p>
                    </td>
                    <td className="py-2 text-right font-mono">{pf.current_stock}</td>
                    <td className="py-2 text-right font-mono font-semibold text-forest-700">
                      {formatNumber(pf.predicted_units, 1)}
                    </td>
                    <td className="py-2 text-right font-mono text-charcoal-700">
                      {pf.lower_units}–{pf.upper_units}
                    </td>
                    <td className="py-2 text-right tabular-nums">{formatCurrency(pf.predicted_revenue)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel
          className="lg:col-span-5"
          title="Seasonal Day-of-Week Pattern"
          subtitle="Average daily units sold by weekday"
        >
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={seasonal?.day_of_week || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                <XAxis dataKey="day" tick={{ fontSize: 11, fill: '#49524D' }} />
                <YAxis tick={{ fontSize: 11, fill: '#49524D' }} />
                <Tooltip />
                <Bar dataKey="avg_units" fill="#C86432" radius={[4, 4, 0, 0]} name="Avg Units" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>
    </div>
  );
}
