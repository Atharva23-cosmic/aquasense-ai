import React, { useEffect, useState } from 'react';
import { AlertTriangle, Check } from 'lucide-react';
import { api } from '../api/client';
import type { AlertItem } from '../types/api';

export const AlertsNotifications: React.FC = () => {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [severity, setSeverity] = useState('');
  const [acknowledged, setAcknowledged] = useState<string>('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getAlerts({
        severity: severity || undefined,
        acknowledged: acknowledged === '' ? undefined : acknowledged === 'true',
      });
      setAlerts(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load().catch(() => {});
  }, [severity, acknowledged]);

  const handleAck = async (id: number) => {
    await api.acknowledgeAlert(id);
    setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, is_acknowledged: true } : a)));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Alerts & Notifications</h2>
          <p className="text-sm text-slate-600">
            Automated threshold exceedance and caution advisories triggered by BIS IS 10500:2012 & WHO checks.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium"
          >
            <option value="">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="Warning">Warning</option>
          </select>

          <select
            value={acknowledged}
            onChange={(e) => setAcknowledged(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium"
          >
            <option value="">All States</option>
            <option value="false">Unacknowledged</option>
            <option value="true">Acknowledged</option>
          </select>
        </div>
      </div>

      <div className="space-y-3">
        {loading ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-400">
            Loading alerts...
          </div>
        ) : alerts.length === 0 ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-400">
            No alerts match the selected filters.
          </div>
        ) : (
          alerts.map((a) => (
            <div
              key={a.id}
              className={`rounded-xl border bg-white p-4 shadow-sm ${
                a.is_acknowledged ? 'border-slate-200 opacity-75' : 'border-slate-300'
              }`}
            >
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        a.severity === 'Critical'
                          ? 'bg-rose-100 text-rose-800'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      <AlertTriangle className="h-3 w-3" /> {a.severity}
                    </span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                      {a.alert_type}
                    </span>
                    {a.sample_code && (
                      <span className="text-xs font-semibold text-navy-900">{a.sample_code}</span>
                    )}
                    <span className="text-xs text-slate-500">· {a.location_label}</span>
                  </div>

                  <div className="text-sm font-semibold text-slate-900">
                    {a.parameter}:{' '}
                    <span className="tabular-nums">
                      {a.observed_value} {a.unit}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500">Reference Threshold: {a.reference_threshold}</div>
                  <p className="text-xs text-slate-700">{a.message}</p>
                </div>

                <div className="flex shrink-0 flex-col items-end gap-2">
                  <span className="text-[11px] text-slate-400 tabular-nums">
                    {new Date(a.created_at).toLocaleString()}
                  </span>
                  {!a.is_acknowledged ? (
                    <button
                      type="button"
                      onClick={() => handleAck(a.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-medium text-teal-800 hover:bg-teal-100"
                    >
                      <Check className="h-3.5 w-3.5" /> Acknowledge
                    </button>
                  ) : (
                    <span className="text-xs font-medium text-teal-700">Acknowledged</span>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
