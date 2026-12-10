import React, { useState } from 'react';
import { api, extractErrorMessage } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { Button, Panel } from '../../components/ui/Primitives';

export function SettingsPage() {
  const { user, activeStore, refreshProfile } = useAuth();
  const { pushToast } = useToast();

  const [profile, setProfile] = useState({
    first_name: user?.first_name || '',
    last_name: user?.last_name || '',
    phone: user?.phone || '',
    job_title: user?.job_title || '',
  });

  const [passwords, setPasswords] = useState({
    current_password: '',
    new_password: '',
  });

  const [newStore, setNewStore] = useState({
    code: '',
    name: '',
    city: '',
    state: '',
    tax_rate_percent: '0.00',
  });

  const canManageStores = user?.role_code === 'super_admin' || user?.role_code === 'store_owner';

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.patch('/auth/me/', profile);
      await refreshProfile();
      pushToast('Profile saved', 'success');
    } catch (err) {
      pushToast('Failed to update profile', 'error', extractErrorMessage(err));
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/auth/change-password/', passwords);
      setPasswords({ current_password: '', new_password: '' });
      pushToast('Password changed successfully', 'success');
    } catch (err) {
      pushToast('Password change failed', 'error', extractErrorMessage(err));
    }
  };

  const handleCreateStore = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/stores/', newStore);
      setNewStore({ code: '', name: '', city: '', state: '', tax_rate_percent: '0.00' });
      await refreshProfile();
      pushToast('New store location added', 'success');
    } catch (err) {
      pushToast('Failed to create store', 'error', extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Configuration</p>
        <h1 className="mt-1 font-display text-2xl font-bold text-charcoal-900">Profile &amp; Store Settings</h1>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="User Profile">
          <form onSubmit={handleSaveProfile} className="space-y-3.5">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium">First Name</label>
                <input
                  value={profile.first_name}
                  onChange={(e) => setProfile({ ...profile, first_name: e.target.value })}
                  className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium">Last Name</label>
                <input
                  value={profile.last_name}
                  onChange={(e) => setProfile({ ...profile, last_name: e.target.value })}
                  className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
                />
              </div>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium">Phone</label>
                <input
                  value={profile.phone}
                  onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                  className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium">Job Title</label>
                <input
                  value={profile.job_title}
                  onChange={(e) => setProfile({ ...profile, job_title: e.target.value })}
                  className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
                />
              </div>
            </div>
            <Button type="submit" variant="primary" size="sm">
              Update Profile
            </Button>
          </form>
        </Panel>

        <Panel title="Security &amp; Password">
          <form onSubmit={handleChangePassword} className="space-y-3.5">
            <div>
              <label className="block text-xs font-medium">Current Password</label>
              <input
                type="password"
                required
                value={passwords.current_password}
                onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">New Password (min 8 chars)</label>
              <input
                type="password"
                required
                minLength={8}
                value={passwords.new_password}
                onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <Button type="submit" variant="secondary" size="sm">
              Change Password
            </Button>
          </form>
        </Panel>
      </div>

      {activeStore && (
        <Panel title={`Active Store Details — ${activeStore.name}`}>
          <div className="grid gap-4 text-xs sm:grid-cols-4">
            <div>
              <p className="text-charcoal-700">Store Code</p>
              <p className="mt-0.5 font-mono font-semibold">{activeStore.code}</p>
            </div>
            <div>
              <p className="text-charcoal-700">Location</p>
              <p className="mt-0.5 font-medium">
                {activeStore.city}, {activeStore.state}
              </p>
            </div>
            <div>
              <p className="text-charcoal-700">Currency</p>
              <p className="mt-0.5 font-medium">
                {activeStore.currency_code} ({activeStore.currency_symbol})
              </p>
            </div>
            <div>
              <p className="text-charcoal-700">Configured Tax Rate</p>
              <p className="mt-0.5 font-mono font-medium">{activeStore.tax_rate_percent}%</p>
            </div>
          </div>
        </Panel>
      )}

      {canManageStores && (
        <Panel title="Add Store Location">
          <form onSubmit={handleCreateStore} className="grid items-end gap-3 sm:grid-cols-5">
            <div>
              <label className="block text-xs font-medium">Code</label>
              <input
                required
                placeholder="RM-NORTH"
                value={newStore.code}
                onChange={(e) => setNewStore({ ...newStore, code: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium">Store Name</label>
              <input
                required
                placeholder="Verdant Market — Northside"
                value={newStore.name}
                onChange={(e) => setNewStore({ ...newStore, name: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium">City</label>
              <input
                value={newStore.city}
                onChange={(e) => setNewStore({ ...newStore, city: e.target.value })}
                className="mt-1 w-full rounded border border-sand-300 px-3 py-1.5 text-sm"
              />
            </div>
            <Button type="submit" variant="primary">
              Add Store
            </Button>
          </form>
        </Panel>
      )}
    </div>
  );
}
