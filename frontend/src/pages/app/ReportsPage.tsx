import React, { useCallback, useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { Button, LoadingState, Panel } from '../../components/ui/Primitives';

const REPORT_TYPES = [
  { id: 'daily_sales', label: 'Daily Sales Report' },
  { id: 'weekly_sales', label: 'Weekly Sales Report' },
  { id: 'monthly_sales', label: 'Monthly Sales Report' },
  { id: 'product_performance', label: 'Product Performance Report' },
  { id: 'profit', label: 'Gross Profit Report' },
  { id: 'inventory_valuation', label: 'Inventory Valuation Report' },
  { id: 'demand_forecast', label: 'Demand Forecasting Report' },
  { id: 'reorder_recommendations', label: 'Reorder Recommendation Report' },
];

export function ReportsPage() {
  const { activeStore } = useAuth();
  const [reportType, setReportType] = useState('daily_sales');
  const [days, setDays] = useState(30);
  const [preview, setPreview] = useState<{ title: string; headers: string[]; rows: any[][] } | null>(null);
  const [loading, setLoading] = useState(true);

  const loadPreview = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/reports/preview/', { params: { type: reportType, days } });
      setPreview(res.data);
    } finally {
      setLoading(false);
    }
  }, [reportType, days, activeStore?.id]);

  useEffect(() => {
    loadPreview();
  }, [loadPreview]);

  const handleDownload = async (format: 'csv' | 'xlsx' | 'pdf') => {
    const res = await api.get('/reports/export/', {
      params: { type: reportType, export: format, days },
      responseType: 'blob',
    });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `retailmind_${reportType}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Reports &amp; Exports</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Operational &amp; Financial Reporting
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="secondary" onClick={() => handleDownload('csv')}>
            <Download className="h-3.5 w-3.5" />
            Download CSV
          </Button>
          <Button size="sm" variant="secondary" onClick={() => handleDownload('xlsx')}>
            <FileSpreadsheet className="h-3.5 w-3.5" />
            Download Excel (.xlsx)
          </Button>
          <Button size="sm" variant="primary" onClick={() => handleDownload('pdf')}>
            <FileText className="h-3.5 w-3.5" />
            Download PDF
          </Button>
        </div>
      </div>

      <Panel>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap gap-2">
            {REPORT_TYPES.map((rt) => (
              <Button
                key={rt.id}
                size="sm"
                variant={reportType === rt.id ? 'primary' : 'secondary'}
                onClick={() => setReportType(rt.id)}
              >
                {rt.label}
              </Button>
            ))}
          </div>
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded border border-sand-300 bg-sand-50 px-3 py-1.5 text-xs"
          >
            <option value={7}>Window: 7 days</option>
            <option value={30}>Window: 30 days</option>
            <option value={90}>Window: 90 days</option>
            <option value={365}>Window: 365 days</option>
          </select>
        </div>
      </Panel>

      {loading ? (
        <LoadingState label="Generating report preview..." />
      ) : (
        <Panel
          title={preview?.title || 'Report Preview'}
          subtitle={`${preview?.rows.length || 0} rows calculated from live database`}
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  {(preview?.headers || []).map((h) => (
                    <th key={h} className="py-2 pr-4 font-semibold">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {(preview?.rows || []).map((row, idx) => (
                  <tr key={idx}>
                    {row.map((cell, cIdx) => (
                      <td key={cIdx} className="py-2 pr-4 tabular-nums">
                        {String(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </div>
  );
}
