import React, { createContext, useCallback, useContext, useState } from 'react';
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react';

type ToastVariant = 'success' | 'error' | 'info';

interface ToastMessage {
  id: number;
  title: string;
  description?: string;
  variant: ToastVariant;
}

interface ToastContextValue {
  pushToast: (title: string, variant?: ToastVariant, description?: string) => void;
}

const ToastContext = createContext<ToastContextValue | undefined>(undefined);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = useCallback((title: string, variant: ToastVariant = 'info', description?: string) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, title, variant, description }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const dismiss = (id: number) => setToasts((prev) => prev.filter((t) => t.id !== id));

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      <div className="fixed bottom-5 right-5 z-50 flex max-w-sm flex-col gap-2.5">
        {toasts.map((t) => {
          const icon =
            t.variant === 'success' ? (
              <CheckCircle2 className="h-5 w-5 text-forest-700 shrink-0" />
            ) : t.variant === 'error' ? (
              <AlertCircle className="h-5 w-5 text-red-600 shrink-0" />
            ) : (
              <Info className="h-5 w-5 text-terracotta-600 shrink-0" />
            );
          return (
            <div
              key={t.id}
              className="flex items-start gap-3 rounded-lg border border-sand-300 bg-white px-4 py-3 shadow-editorial"
              role="status"
            >
              {icon}
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold text-charcoal-900">{t.title}</p>
                {t.description && <p className="mt-0.5 text-xs text-charcoal-700">{t.description}</p>}
              </div>
              <button
                onClick={() => dismiss(t.id)}
                className="text-charcoal-700 hover:text-charcoal-900"
                aria-label="Dismiss notification"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used inside ToastProvider');
  return ctx;
}
