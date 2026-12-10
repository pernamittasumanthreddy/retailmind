import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Lock, Mail, ArrowRight } from 'lucide-react';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { extractErrorMessage } from '../../services/api';
import { Button } from '../../components/ui/Primitives';

const DEMO_ACCOUNTS = [
  { label: 'Store Owner', email: 'owner@retailmind.local', pass: 'RetailOwner#2026', desc: 'Full store & profit access' },
  { label: 'Inventory Manager', email: 'inventory@retailmind.local', pass: 'RetailInv#2026', desc: 'Catalog, stock & POs' },
  { label: 'Sales Analyst', email: 'analyst@retailmind.local', pass: 'RetailAnalyst#2026', desc: 'ML forecasts & reports' },
  { label: 'Super Admin', email: 'admin@retailmind.local', pass: 'RetailAdmin#2026', desc: 'Users, stores & audit logs' },
];

export function LoginPage() {
  const { login } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const showDemoHighlight = searchParams.get('demo') === '1';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await login(email, password);
      pushToast(`Welcome back, ${user.first_name || user.username}`, 'success');
      navigate('/app');
    } catch (err) {
      setError(extractErrorMessage(err, 'Invalid email or password.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoSignIn = async (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail);
    setPassword(demoPass);
    setError('');
    setSubmitting(true);
    try {
      const user = await login(demoEmail, demoPass);
      pushToast(`Signed in as ${user.role_name}`, 'success');
      navigate('/app');
    } catch (err) {
      setError(extractErrorMessage(err, 'Demo login failed. Ensure backend seed command ran.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto grid max-w-5xl gap-8 px-4 py-12 sm:px-6 lg:grid-cols-12 lg:px-8">
      <div className="rounded-lg border border-sand-200 bg-white p-7 shadow-editorial lg:col-span-6">
        <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">RetailMind Access</p>
        <h1 className="mt-2 font-display text-2xl font-bold text-charcoal-900">Sign in to your store</h1>
        <p className="mt-1 text-sm text-charcoal-700">Access demand forecasts, inventory ledgers, and profit analytics.</p>

        {error && (
          <div className="mt-4 rounded-md border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-800">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-charcoal-800" htmlFor="login-email">
              Email Address
            </label>
            <div className="relative mt-1">
              <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-charcoal-700" />
              <input
                id="login-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="owner@retailmind.local"
                className="w-full rounded-md border border-sand-300 bg-sand-50 py-2 pl-9 pr-3 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label className="block text-xs font-medium text-charcoal-800" htmlFor="login-password">
                Password
              </label>
              <Link to="/forgot-password" className="text-xs font-medium text-forest-700 hover:underline">
                Forgot password?
              </Link>
            </div>
            <div className="relative mt-1">
              <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-charcoal-700" />
              <input
                id="login-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="w-full rounded-md border border-sand-300 bg-sand-50 py-2 pl-9 pr-3 text-sm focus:border-forest-700 focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <Button type="submit" variant="primary" className="w-full" disabled={submitting}>
            {submitting ? 'Signing In...' : 'Sign In'}
            <ArrowRight className="h-4 w-4" />
          </Button>
        </form>

        <p className="mt-5 text-center text-xs text-charcoal-700">
          New to RetailMind?{' '}
          <Link to="/register" className="font-semibold text-forest-700 hover:underline">
            Register a store account
          </Link>
        </p>
      </div>

      <div
        className={`rounded-lg border p-7 lg:col-span-6 ${
          showDemoHighlight ? 'border-forest-600 bg-forest-50/70' : 'border-sand-200 bg-sand-100/70'
        }`}
      >
        <p className="text-xs font-semibold uppercase tracking-widest text-forest-700">Local Seeded Demo Roles</p>
        <h2 className="mt-2 font-display text-xl font-bold text-charcoal-900">One-Click Role Exploration</h2>
        <p className="mt-1.5 text-xs leading-relaxed text-charcoal-700">
          Sign directly into the seeded Verdant Market stores to inspect live database records, trained Scikit-learn
          models, and role-based permissions.
        </p>
        <div className="mt-5 space-y-2.5">
          {DEMO_ACCOUNTS.map((acc) => (
            <button
              key={acc.email}
              type="button"
              disabled={submitting}
              onClick={() => handleDemoSignIn(acc.email, acc.pass)}
              className="flex w-full items-center justify-between rounded-md border border-sand-300 bg-white px-4 py-3 text-left transition-colors hover:border-forest-700 hover:bg-forest-50/50"
            >
              <div>
                <p className="text-sm font-semibold text-charcoal-900">{acc.label}</p>
                <p className="text-xs text-charcoal-700">
                  {acc.email} &bull; {acc.desc}
                </p>
              </div>
              <ArrowRight className="h-4 w-4 text-forest-700" />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
