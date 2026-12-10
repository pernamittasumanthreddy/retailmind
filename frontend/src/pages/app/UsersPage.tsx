import React, { useCallback, useEffect, useState } from 'react';
import { Plus, Shield } from 'lucide-react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import type { Store, User } from '../../types';
import { formatDateTime } from '../../utils/format';
import { Badge, Button, LoadingState, Modal, Panel } from '../../components/ui/Primitives';

export function UsersPage() {
  const { stores } = useAuth();
  const { pushToast } = useToast();

  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<any[]>([]);
  const [logins, setLogins] = useState<any[]>([]);
  const [audits, setAudits] = useState<any[]>([]);
  const [tab, setTab] = useState<'users' | 'logins' | 'audit'>('users');
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    email: '',
    username: '',
    first_name: '',
    last_name: '',
    password: 'RetailUser#2026',
    role_id: '',
    store_ids: [] as number[],
  });

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    try {
      const [uRes, rRes, lRes, aRes] = await Promise.all([
        api.get('/auth/users/'),
        api.get('/auth/roles/'),
        api.get('/auth/login-activity/'),
        api.get('/audit/'),
      ]);
      setUsers(uRes.data.results || uRes.data);
      const roleList = rRes.data || [];
      setRoles(roleList);
      setLogins(lRes.data.results || lRes.data);
      setAudits(aRes.data.results || aRes.data);
      if (roleList.length > 0 && !form.role_id) {
        setForm((prev) => ({
          ...prev,
          role_id: String(roleList[roleList.length - 1].id),
          store_ids: stores[0]?.id ? [stores[0].id] : [],
        }));
      }
    } finally {
      setLoading(false);
    }
  }, [stores]);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/auth/users/', {
        ...form,
        role_id: Number(form.role_id),
      });
      pushToast(`Created user ${form.email}`, 'success');
      setModalOpen(false);
      loadAdminData();
    } catch (err) {
      pushToast('Failed to create user', 'error', extractErrorMessage(err));
    }
  };

  const toggleStatus = async (u: User) => {
    const next = u.account_status === 'active' ? 'suspended' : 'active';
    await api.patch(`/auth/users/${u.id}/`, { account_status: next });
    pushToast(`${u.email} marked ${next}`, 'info');
    loadAdminData();
  };

  if (loading && users.length === 0) return <LoadingState label="Loading user directory and audit trails..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Administration</p>
          <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">
            Users, Roles &amp; Security Audit
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant={tab === 'users' ? 'primary' : 'secondary'} onClick={() => setTab('users')}>
            Users ({users.length})
          </Button>
          <Button size="sm" variant={tab === 'logins' ? 'primary' : 'secondary'} onClick={() => setTab('logins')}>
            Login Activity
          </Button>
          <Button size="sm" variant={tab === 'audit' ? 'primary' : 'secondary'} onClick={() => setTab('audit')}>
            Audit Logs
          </Button>
          <Button size="sm" variant="accent" onClick={() => setModalOpen(true)}>
            <Plus className="h-3.5 w-3.5" />
            Add User
          </Button>
        </div>
      </div>

      {tab === 'users' && (
        <Panel title="User Accounts & Store Assignments">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2 font-semibold">User</th>
                  <th className="py-2 font-semibold">Role</th>
                  <th className="py-2 font-semibold">Assigned Stores</th>
                  <th className="py-2 font-semibold">Status</th>
                  <th className="py-2 font-semibold">Last Login</th>
                  <th className="py-2 text-right font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5">
                      <p className="font-medium text-charcoal-900">
                        {u.first_name} {u.last_name}
                      </p>
                      <p className="text-[11px] text-charcoal-700">{u.email}</p>
                    </td>
                    <td className="py-2.5">
                      <Badge tone="forest">
                        <Shield className="mr-1 h-3 w-3" />
                        {u.role_name}
                      </Badge>
                    </td>
                    <td className="py-2.5 text-charcoal-700">
                      {(u.assigned_stores_detail || []).map((s: Store) => s.code).join(', ') || 'All'}
                    </td>
                    <td className="py-2.5">
                      <Badge tone={u.account_status === 'active' ? 'forest' : 'danger'}>{u.account_status}</Badge>
                    </td>
                    <td className="py-2.5 text-charcoal-700">{formatDateTime(u.last_login)}</td>
                    <td className="py-2.5 text-right">
                      <Button size="sm" variant="secondary" onClick={() => toggleStatus(u)}>
                        {u.account_status === 'active' ? 'Suspend' : 'Activate'}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {tab === 'logins' && (
        <Panel title="Login Activity Logs">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2">Timestamp</th>
                  <th className="py-2">Email Attempted</th>
                  <th className="py-2">Outcome</th>
                  <th className="py-2">IP Address</th>
                  <th className="py-2">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {logins.map((l) => (
                  <tr key={l.id}>
                    <td className="py-2 text-charcoal-700">{formatDateTime(l.timestamp)}</td>
                    <td className="py-2 font-medium">{l.email_attempted}</td>
                    <td className="py-2">
                      <Badge tone={l.success ? 'forest' : 'danger'}>{l.success ? 'Success' : 'Failed'}</Badge>
                    </td>
                    <td className="py-2 font-mono">{l.ip_address || '127.0.0.1'}</td>
                    <td className="py-2 text-charcoal-700">{l.failure_reason || 'Authenticated'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {tab === 'audit' && (
        <Panel title="Operational Audit Trail">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-sand-200 text-charcoal-700">
                  <th className="py-2">Timestamp</th>
                  <th className="py-2">Actor</th>
                  <th className="py-2">Action</th>
                  <th className="py-2">Resource</th>
                  <th className="py-2">Summary</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand-100">
                {audits.map((a) => (
                  <tr key={a.id}>
                    <td className="py-2 text-charcoal-700">{formatDateTime(a.created_at)}</td>
                    <td className="py-2 font-medium">{a.actor_email || 'System'}</td>
                    <td className="py-2 font-mono text-[11px]">{a.action}</td>
                    <td className="py-2">{a.resource_type}</td>
                    <td className="py-2 text-charcoal-700">{a.summary}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Create Store User">
        <form onSubmit={handleCreateUser} className="space-y-3.5">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">First Name</label>
              <input
                required
                value={form.first_name}
                onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Last Name</label>
              <input
                value={form.last_name}
                onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium">Email</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value, username: e.target.value.split('@')[0] })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">Role</label>
              <select
                value={form.role_id}
                onChange={(e) => setForm({ ...form, role_id: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              >
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium">Temporary Password</label>
            <input
              type="password"
              required
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Create User
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
