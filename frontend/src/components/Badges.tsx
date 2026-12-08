import React from 'react';
import type { AssessmentStatus } from '../types/api';

export const StatusBadge: React.FC<{ status: AssessmentStatus | string }> = ({ status }) => {
  const styles: Record<string, string> = {
    Safe: 'bg-teal-50 text-teal-800 border-teal-200',
    'Moderate Risk': 'bg-amber-50 text-amber-800 border-amber-200',
    'High Risk': 'bg-rose-50 text-rose-800 border-rose-200',
    'Assessment Unavailable': 'bg-slate-100 text-slate-700 border-slate-300',
  };
  const dotStyles: Record<string, string> = {
    Safe: 'bg-teal-600',
    'Moderate Risk': 'bg-amber-500',
    'High Risk': 'bg-rose-600',
    'Assessment Unavailable': 'bg-slate-400',
  };

  const cls = styles[status] ?? styles['Assessment Unavailable'];
  const dot = dotStyles[status] ?? dotStyles['Assessment Unavailable'];

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {status}
    </span>
  );
};

export const OriginBadge: React.FC<{ origin: string }> = ({ origin }) => {
  if (origin === 'DEMO_PUNE') {
    return (
      <span className="inline-flex items-center rounded border border-dashed border-slate-300 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-600">
        Demo Pune
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded border border-navy-100 bg-navy-50 px-2 py-0.5 text-[11px] font-medium text-navy-800">
      Manual Entry
    </span>
  );
};

export const ParamStatusBadge: React.FC<{ status: 'Normal' | 'Caution' | 'Abnormal' }> = ({ status }) => {
  const styles = {
    Normal: 'bg-teal-50 text-teal-800 border-teal-200',
    Caution: 'bg-amber-50 text-amber-800 border-amber-200',
    Abnormal: 'bg-rose-50 text-rose-800 border-rose-200',
  };
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium ${styles[status]}`}>
      {status}
    </span>
  );
};
