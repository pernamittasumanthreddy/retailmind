import React, { useCallback, useEffect, useState } from 'react';
import { Bell, CheckCheck, RefreshCw } from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { NotificationItem } from '../../types';
import { formatDateTime } from '../../utils/format';
import { Badge, Button, EmptyState, LoadingState, Panel } from '../../components/ui/Primitives';

export function NotificationsPage() {
  const { activeStore } = useAuth();
  const { pushToast } = useToast();
  const [alerts, setAlerts] = useState<NotificationItem[]>([]);
  const [filterRead, setFilterRead] = useState<'all' | 'false'>('all');
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);

  const loadAlerts = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/notifications/', {
        params: filterRead === 'false' ? { is_read: 'false' } : undefined,
      });
      setAlerts(res.data.results || res.data);
    } finally {
      setLoading(false);
    }
  }, [filterRead, activeStore?.id]);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  const handleScan = async () => {
    setScanning(true);
    try {
      const res = await api.post('/notifications/scan/');
      pushToast(`Alert scan complete: ${res.data.new_alerts_created} new alerts`, 'info');
      loadAlerts();
    } finally {
      setScanning(false);
    }
  };

  const handleMarkRead = async (id: number) => {
    await api.post(`/notifications/${id}/mark-read/`);
    loadAlerts();
  };

  const handleMarkAllRead = async () => {
    await api.post('/notifications/mark-all-read/');
    pushToast('All notifications marked read', 'success');
    loadAlerts();
  };

  if (loading && alerts.length === 0) return <LoadingState label="Loading alert center..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Notification Center</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Inventory, Margin &amp; Demand Alerts
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant={filterRead === 'all' ? 'primary' : 'secondary'} onClick={() => setFilterRead('all')}>
            All Alerts
          </Button>
          <Button size="sm" variant={filterRead === 'false' ? 'primary' : 'secondary'} onClick={() => setFilterRead('false')}>
            Unread Only
          </Button>
          <Button size="sm" variant="secondary" disabled={scanning} onClick={handleScan}>
            <RefreshCw className={`h-3.5 w-3.5 ${scanning ? 'animate-spin' : ''}`} />
            Scan Store
          </Button>
          <Button size="sm" variant="accent" onClick={handleMarkAllRead}>
            <CheckCheck className="h-3.5 w-3.5" />
            Mark All Read
          </Button>
        </div>
      </div>

      {alerts.length === 0 ? (
        <EmptyState
          title="No alerts in this view"
          description="Your store thresholds, expiry windows, and margins are currently clear."
        />
      ) : (
        <Panel>
          <div className="space-y-3">
            {alerts.map((a) => (
              <div
                key={a.id}
                className={`flex flex-wrap items-start justify-between gap-3 rounded-md border p-4 ${
                  a.is_read ? 'border-sand-200 bg-white opacity-75' : 'border-terracotta-100 bg-terracotta-50/35'
                }`}
              >
                <div className="flex items-start gap-3">
                  <Bell className="mt-0.5 h-4 w-4 text-terracotta-600" />
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-charcoal-900">{a.title}</span>
                      <Badge
                        tone={a.severity === 'critical' ? 'danger' : a.severity === 'warning' ? 'amber' : 'forest'}
                      >
                        {a.severity}
                      </Badge>
                      <Badge tone="neutral">{a.alert_type.replace(/_/g, ' ')}</Badge>
                    </div>
                    <p className="mt-1 text-xs text-charcoal-700">{a.message}</p>
                    <p className="mt-1 text-[10px] text-charcoal-700">{formatDateTime(a.created_at)}</p>
                  </div>
                </div>
                {!a.is_read && (
                  <Button size="sm" variant="secondary" onClick={() => handleMarkRead(a.id)}>
                    Mark Read
                  </Button>
                )}
              </div>
            ))}
          </div>
        </Panel>
      )}
    </div>
  );
}
