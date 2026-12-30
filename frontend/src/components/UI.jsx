import React from 'react';
import { AlertTriangle, Inbox, Loader2 } from 'lucide-react';

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0F1F4B] tracking-tight">{title}</h1>
        {subtitle && <p className="text-sm text-slate-500 mt-0.5">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </div>
  );
}

export function KpiCard({ title, value, subtitle, icon: Icon, tone = 'indigo' }) {
  const tones = {
    indigo: 'bg-indigo-50 text-indigo-600',
    navy: 'bg-slate-100 text-[#0F1F4B]',
    green: 'bg-emerald-50 text-emerald-600',
    red: 'bg-rose-50 text-rose-600',
    orange: 'bg-amber-50 text-amber-600',
  };
  return (
    <div className="card p-5 hover:shadow-soft transition-shadow duration-200">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</p>
          <p className="text-2xl font-bold text-[#0F1F4B] mt-2 tabular-nums">{value}</p>
          {subtitle && <p className="text-xs text-slate-500 mt-1">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-xl shrink-0 ${tones[tone] || tones.indigo}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
    </div>
  );
}

export function LoadingState({ label = 'Loading academic data...' }) {
  return (
    <div className="card p-12 flex flex-col items-center justify-center text-slate-500">
      <Loader2 className="w-7 h-7 animate-spin text-indigo-600 mb-3" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3.5 flex items-center justify-between gap-3 text-rose-700 text-sm mb-5">
      <div className="flex items-center gap-2.5">
        <AlertTriangle className="w-4 h-4 shrink-0" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button onClick={onRetry} className="text-xs font-semibold underline hover:text-rose-900">
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title = 'No records found', message = 'Try adjusting your filters or upload new result data.', action }) {
  return (
    <div className="card p-12 flex flex-col items-center justify-center text-center">
      <div className="w-12 h-12 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mb-3">
        <Inbox className="w-6 h-6" />
      </div>
      <h3 className="text-base font-semibold text-slate-800">{title}</h3>
      <p className="text-sm text-slate-500 mt-1 max-w-sm">{message}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function StatusBadge({ status }) {
  const s = String(status || '').toUpperCase();
  if (s === 'PASS' || s === 'CLEARED' || s === 'COMPLETED') {
    return <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/70">{s}</span>;
  }
  if (s === 'FAIL' || s === 'ABSENT' || s === 'FAILED') {
    return <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200/70">{s}</span>;
  }
  if (s === 'ATKT' || s === 'PENDING' || s === 'PASS_WITH_GRACE' || s === 'GRACE' || s === 'COMPLETED_WITH_ERRORS' || s === 'WARNING' || s === 'MODERATE') {
    return <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200/70">{s.replaceAll('_', ' ')}</span>;
  }
  if (s === 'CRITICAL' || s === 'HIGH') {
    return <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-100 text-rose-800 border border-rose-300">{s}</span>;
  }
  return <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700">{s || 'N/A'}</span>;
}

export function SyntheticNotice({ show }) {
  if (!show) return null;
  return (
    <div className="mb-5 rounded-2xl border border-indigo-200/70 bg-indigo-50/70 px-4 py-2.5 text-xs text-indigo-900 flex items-center gap-2">
      <span className="px-2 py-0.5 rounded-md bg-indigo-600 text-white font-semibold uppercase tracking-wide text-[10px]">
        Synthetic Demo Data
      </span>
      <span>
        Current analytics include clearly labelled synthetic sample records for demonstration and testing — not official RGPV student results.
      </span>
    </div>
  );
}
