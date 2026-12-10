import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Sparkles, Upload } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { formatDateTime } from '../../utils/format';
import { Badge, Button, LoadingState, Panel } from '../../components/ui/Primitives';

const CANONICAL_FIELDS = [
  'date',
  'product_id',
  'product_name',
  'category',
  'quantity_sold',
  'unit_selling_price',
  'unit_purchase_price',
  'discount',
];

export function DatasetsPage() {
  const { activeStore } = useAuth();
  const { pushToast } = useToast();

  const [datasets, setDatasets] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [mappingDraft, setMappingDraft] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [confirming, setConfirming] = useState(false);

  const loadDatasets = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/forecasting/datasets/');
      const list = res.data.results || res.data;
      setDatasets(list);
      if (list.length > 0 && !selected) {
        setSelected(list[0]);
        setMappingDraft(list[0].column_mapping || {});
      }
    } finally {
      setLoading(false);
    }
  }, [activeStore?.id]);

  useEffect(() => {
    loadDatasets();
  }, [loadDatasets]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    fd.append('name', file.name);
    try {
      const res = await api.post('/forecasting/datasets/upload/', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setSelected(res.data);
      setMappingDraft(res.data.column_mapping || {});
      pushToast(`Validated ${file.name}: ${res.data.valid_rows} valid rows`, 'success');
      loadDatasets();
    } catch (err) {
      pushToast('Upload failed', 'error', extractErrorMessage(err));
    } finally {
      e.target.value = '';
    }
  };

  const handleRemap = async () => {
    if (!selected) return;
    try {
      const res = await api.post(`/forecasting/datasets/${selected.id}/remap/`, {
        column_mapping: mappingDraft,
      });
      setSelected(res.data);
      pushToast('Column mapping updated & re-validated', 'success');
      loadDatasets();
    } catch (err) {
      pushToast('Remapping failed', 'error', extractErrorMessage(err));
    }
  };

  const handleConfirmImport = async () => {
    if (!selected) return;
    setConfirming(true);
    try {
      const res = await api.post(`/forecasting/datasets/${selected.id}/confirm/`, { sync_products: true });
      setSelected(res.data.dataset);
      pushToast(`Imported ${res.data.imported_rows} historical sales rows`, 'success');
      loadDatasets();
    } catch (err) {
      pushToast('Import failed', 'error', extractErrorMessage(err));
    } finally {
      setConfirming(false);
    }
  };

  const handleGenerateSynthetic = async () => {
    setGenerating(true);
    try {
      const res = await api.post('/forecasting/datasets/generate-synthetic/', { days: 120 });
      setSelected(res.data.dataset);
      setMappingDraft(res.data.dataset.column_mapping || {});
      pushToast(`Generated & imported ${res.data.imported_rows} synthetic demo records`, 'success');
      loadDatasets();
    } catch (err) {
      pushToast('Synthetic generation failed', 'error', extractErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  if (loading && datasets.length === 0) return <LoadingState label="Loading dataset history..." />;

  const detectedCols: string[] = selected?.validation_report?.detected_columns || [];
  const previewRows: any[] = selected?.validation_report?.preview_rows || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">
            Dataset Ingestion &amp; Validation
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Historical Sales CSV &amp; Demo Generator
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="secondary" disabled={generating} onClick={handleGenerateSynthetic}>
            <Sparkles className="h-3.5 w-3.5" />
            {generating ? 'Generating...' : 'Generate Synthetic Demo (120d)'}
          </Button>
          <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md bg-forest-700 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-forest-800">
            <Upload className="h-3.5 w-3.5" />
            Upload Sales CSV
            <input type="file" accept=".csv" className="hidden" onChange={handleUpload} />
          </label>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Import History */}
        <Panel className="lg:col-span-4" title="Import History">
          <div className="space-y-2.5">
            {datasets.map((d) => (
              <button
                key={d.id}
                onClick={() => {
                  setSelected(d);
                  setMappingDraft(d.column_mapping || {});
                }}
                className={`w-full rounded-md border p-3 text-left text-xs transition-colors ${
                  selected?.id === d.id
                    ? 'border-forest-700 bg-forest-50'
                    : 'border-sand-200 bg-white hover:bg-sand-50'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-semibold text-charcoal-900">{d.name}</span>
                  <Badge tone={d.status === 'imported' ? 'forest' : d.status === 'failed' ? 'danger' : 'amber'}>
                    {d.status}
                  </Badge>
                </div>
                <div className="mt-1.5 flex items-center justify-between text-[11px] text-charcoal-700">
                  <span>
                    {d.valid_rows} valid / {d.invalid_rows} invalid / {d.duplicate_rows} dup
                  </span>
                  {d.is_synthetic && <Badge tone="terracotta">Synthetic Demo</Badge>}
                </div>
                <p className="mt-1 text-[10px] text-charcoal-700">{formatDateTime(d.uploaded_at)}</p>
              </button>
            ))}
          </div>
        </Panel>

        {/* Validation & Preview Inspector */}
        <div className="space-y-6 lg:col-span-8">
          {selected && (
            <>
              <Panel
                title={`Validation Report — ${selected.file_name}`}
                subtitle={`Total: ${selected.total_rows} | Valid: ${selected.valid_rows} | Invalid: ${selected.invalid_rows} | Duplicates Removed: ${selected.duplicate_rows}`}
                actions={
                  selected.status !== 'imported' && selected.valid_rows > 0 ? (
                    <Button size="sm" variant="primary" disabled={confirming} onClick={handleConfirmImport}>
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {confirming ? 'Importing...' : 'Confirm & Import Rows'}
                    </Button>
                  ) : (
                    <Badge tone="forest">Imported to Ledger</Badge>
                  )
                }
              >
                {/* Column Mapping */}
                {detectedCols.length > 0 && (
                  <div className="mb-5 rounded-md border border-sand-200 bg-sand-50 p-4">
                    <div className="mb-3 flex items-center justify-between">
                      <span className="text-xs font-semibold text-charcoal-900">CSV Column Mapping</span>
                      {selected.status !== 'imported' && (
                        <Button size="sm" variant="secondary" onClick={handleRemap}>
                          Re-Validate Mapping
                        </Button>
                      )}
                    </div>
                    <div className="grid gap-2.5 sm:grid-cols-4">
                      {CANONICAL_FIELDS.map((field) => (
                        <div key={field}>
                          <label className="block font-mono text-[10px] font-semibold text-charcoal-700">{field}</label>
                          <select
                            value={mappingDraft[field] || ''}
                            onChange={(e) => setMappingDraft({ ...mappingDraft, [field]: e.target.value })}
                            className="mt-1 w-full rounded border border-sand-300 bg-white px-2 py-1 text-xs"
                          >
                            <option value="">-- Unmapped --</option>
                            {detectedCols.map((col) => (
                              <option key={col} value={col}>
                                {col}
                              </option>
                            ))}
                          </select>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Preview Table */}
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-sand-200 text-charcoal-700">
                        <th className="py-2">Date</th>
                        <th className="py-2">SKU</th>
                        <th className="py-2">Product</th>
                        <th className="py-2">Category</th>
                        <th className="py-2 text-right">Qty</th>
                        <th className="py-2 text-right">Price</th>
                        <th className="py-2 text-right">Cost</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-sand-100">
                      {previewRows.map((row, i) => (
                        <tr key={i}>
                          <td className="py-2 font-mono">{row.date}</td>
                          <td className="py-2 font-mono">{row.product_id}</td>
                          <td className="py-2">{row.product_name}</td>
                          <td className="py-2 text-charcoal-700">{row.category}</td>
                          <td className="py-2 text-right font-mono">{row.quantity_sold}</td>
                          <td className="py-2 text-right font-mono">${row.unit_selling_price}</td>
                          <td className="py-2 text-right font-mono">${row.unit_purchase_price}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Panel>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
