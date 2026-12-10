import React from 'react';
import { Loader2, Inbox, X } from 'lucide-react';

type ButtonVariant = 'primary' | 'secondary' | 'accent' | 'ghost' | 'danger';

export function Button({
  variant = 'primary',
  size = 'md',
  className = '',
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: 'sm' | 'md' | 'lg';
}) {
  const base =
    'inline-flex items-center justify-center gap-2 rounded-md font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-forest-700/30 disabled:opacity-50 disabled:cursor-not-allowed';
  const variants: Record<ButtonVariant, string> = {
    primary: 'bg-forest-700 text-white hover:bg-forest-800',
    secondary: 'border border-sand-300 bg-white text-charcoal-900 hover:bg-sand-100',
    accent: 'bg-terracotta-600 text-white hover:bg-terracotta-700',
    ghost: 'text-charcoal-800 hover:bg-sand-100',
    danger: 'bg-red-700 text-white hover:bg-red-800',
  };
  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-sm',
  };
  return (
    <button className={`${base} ${variants[variant]} ${sizes[size]} ${className}`} {...props}>
      {children}
    </button>
  );
}

type BadgeTone = 'forest' | 'terracotta' | 'neutral' | 'danger' | 'amber';

export function Badge({
  tone = 'neutral',
  children,
  className = '',
}: {
  tone?: BadgeTone;
  children: React.ReactNode;
  className?: string;
}) {
  const tones: Record<BadgeTone, string> = {
    forest: 'bg-forest-50 text-forest-800 border-forest-200',
    terracotta: 'bg-terracotta-50 text-terracotta-700 border-terracotta-100',
    neutral: 'bg-sand-100 text-charcoal-800 border-sand-300',
    danger: 'bg-red-50 text-red-800 border-red-200',
    amber: 'bg-amber-50 text-amber-800 border-amber-200',
  };
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium capitalize ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function Panel({
  children,
  className = '',
  title,
  subtitle,
  actions,
}: {
  children: React.ReactNode;
  className?: string;
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
}) {
  return (
    <section className={`rounded-lg border border-sand-200 bg-white shadow-sm ${className}`}>
      {(title || actions) && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sand-200 px-5 py-3.5">
          <div>
            {title && <h3 className="text-sm font-semibold text-charcoal-900">{title}</h3>}
            {subtitle && <p className="mt-0.5 text-xs text-charcoal-700">{subtitle}</p>}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

export function StatTile({
  label,
  value,
  hint,
  icon,
  tone = 'default',
}: {
  label: string;
  value: string | number;
  hint?: string;
  icon?: React.ReactNode;
  tone?: 'default' | 'forest' | 'terracotta' | 'danger';
}) {
  const accentBar =
    tone === 'forest'
      ? 'border-l-forest-700'
      : tone === 'terracotta'
        ? 'border-l-terracotta-600'
        : tone === 'danger'
          ? 'border-l-red-600'
          : 'border-l-sand-300';
  return (
    <div className={`rounded-lg border border-sand-200 border-l-4 ${accentBar} bg-white p-4 shadow-sm`}>
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider text-charcoal-700">{label}</span>
        {icon && <span className="text-charcoal-700">{icon}</span>}
      </div>
      <div className="mt-2 text-2xl font-semibold tracking-tight text-charcoal-900 tabular-nums">{value}</div>
      {hint && <p className="mt-1 text-xs text-charcoal-700">{hint}</p>}
    </div>
  );
}

export function Modal({
  open,
  onClose,
  title,
  children,
  maxWidth = 'max-w-xl',
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  maxWidth?: string;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal-900/50 p-4">
      <div className={`w-full ${maxWidth} max-h-[90vh] overflow-y-auto rounded-lg border border-sand-200 bg-white shadow-xl`}>
        <div className="flex items-center justify-between border-b border-sand-200 px-5 py-3.5">
          <h3 className="text-base font-semibold text-charcoal-900">{title}</h3>
          <button
            onClick={onClose}
            className="rounded p-1 text-charcoal-700 hover:bg-sand-100 hover:text-charcoal-900"
            aria-label="Close modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

export function LoadingState({ label = 'Loading store intelligence...' }: { label?: string }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 rounded-lg border border-sand-200 bg-white p-8 text-charcoal-700">
      <Loader2 className="h-6 w-6 animate-spin text-forest-700" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-sand-300 bg-sand-50 px-6 py-12 text-center">
      <Inbox className="h-8 w-8 text-charcoal-700" />
      <h4 className="mt-3 text-sm font-semibold text-charcoal-900">{title}</h4>
      <p className="mt-1 max-w-md text-xs text-charcoal-700">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
