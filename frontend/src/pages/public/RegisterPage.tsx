import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { extractErrorMessage } from '../../services/api';
import { Button } from '../../components/ui/Primitives';

export function RegisterPage() {
  const { register } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    email: '',
    password: '',
    role_code: 'store_owner',
    store_name: '',
    job_title: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await register(form);
      pushToast(`Account created for ${user.first_name}`, 'success');
      navigate('/app');
    } catch (err) {
      setError(extractErrorMessage(err, 'Registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl px-4 py-12 sm:px-6">
      <div className="rounded-lg border border-sand-200 bg-white p-7 shadow-editorial">
        <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Get Started</p>
        <h1 className="mt-2 font-display text-2xl font-bold text-charcoal-900">Create your RetailMind account</h1>
        <p className="mt-1 text-sm text-charcoal-700">Set up your retail workspace and start forecasting locally.</p>

        {error && (
          <div className="mt-4 rounded-md border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-800">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-charcoal-800">First Name</label>
              <input
                required
                value={form.first_name}
                onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal-800">Last Name</label>
              <input
                value={form.last_name}
                onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-charcoal-800">Work Email</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-charcoal-800">Role</label>
              <select
                value={form.role_code}
                onChange={(e) => setForm({ ...form, role_code: e.target.value })}
                className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
              >
                <option value="store_owner">Store Owner</option>
                <option value="inventory_manager">Inventory Manager</option>
                <option value="sales_analyst">Sales Analyst</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal-800">Store Name (Optional)</label>
              <input
                value={form.store_name}
                onChange={(e) => setForm({ ...form, store_name: e.target.value })}
                placeholder="e.g. Oakridge Grocer"
                className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-charcoal-800">Password (min 8 characters)</label>
            <input
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
            />
          </div>

          <Button type="submit" variant="primary" className="w-full" disabled={submitting}>
            {submitting ? 'Creating Account...' : 'Create Account'}
          </Button>
        </form>

        <p className="mt-5 text-center text-xs text-charcoal-700">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-forest-700 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
