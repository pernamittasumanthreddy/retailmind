import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, extractErrorMessage } from '../../services/api';
import { useToast } from '../../contexts/ToastContext';
import { Button } from '../../components/ui/Primitives';

export function ForgotPasswordPage() {
  const { pushToast } = useToast();
  const [email, setEmail] = useState('');
  const [issuedToken, setIssuedToken] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [step, setStep] = useState<'request' | 'confirm' | 'done'>('request');
  const [error, setError] = useState('');

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      const res = await api.post('/auth/password-reset/request/', { email });
      if (res.data.local_reset_token) {
        setIssuedToken(res.data.local_reset_token);
        setToken(res.data.local_reset_token);
      }
      setStep('confirm');
      pushToast('Local password reset token generated', 'info');
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/auth/password-reset/confirm/', { token, new_password: newPassword });
      setStep('done');
      pushToast('Password reset successful', 'success');
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14">
      <div className="rounded-lg border border-sand-200 bg-white p-7 shadow-editorial">
        <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Local Recovery</p>
        <h1 className="mt-2 font-display text-2xl font-bold text-charcoal-900">Reset your password</h1>

        {error && (
          <div className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-xs text-red-800">{error}</div>
        )}

        {step === 'request' && (
          <form onSubmit={handleRequest} className="mt-5 space-y-4">
            <div>
              <label className="block text-xs font-medium text-charcoal-800">Account Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm"
              />
            </div>
            <Button type="submit" variant="primary" className="w-full">
              Generate Local Reset Token
            </Button>
          </form>
        )}

        {step === 'confirm' && (
          <form onSubmit={handleConfirm} className="mt-5 space-y-4">
            {issuedToken && (
              <div className="rounded border border-forest-200 bg-forest-50 p-3 text-xs text-forest-800">
                Local offline reset token: <code className="font-mono font-bold">{issuedToken}</code>
              </div>
            )}
            <div>
              <label className="block text-xs font-medium text-charcoal-800">Reset Token</label>
              <input
                required
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 font-mono text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal-800">New Password</label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1 w-full rounded-md border border-sand-300 bg-sand-50 px-3 py-2 text-sm"
              />
            </div>
            <Button type="submit" variant="primary" className="w-full">
              Confirm New Password
            </Button>
          </form>
        )}

        {step === 'done' && (
          <div className="mt-5 space-y-4">
            <p className="text-sm text-charcoal-700">Your password has been updated cleanly.</p>
            <Link to="/login">
              <Button variant="primary" className="w-full">
                Return to Sign In
              </Button>
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
