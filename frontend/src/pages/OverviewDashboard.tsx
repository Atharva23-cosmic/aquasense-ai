import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Droplet,
  FlaskConical,
  Gauge,
  Thermometer,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { OriginBadge, StatusBadge } from '../components/Badges';
import type { DashboardOverview } from '../types/api';

type MetricKey = 'ph' | 'tds_mg_l' | 'turbidity_ntu';

export const OverviewDashboard: React.FC = () => {
  const [origin, setOrigin] = useState<'ALL' | 'USER_MANUAL' | 'DEMO_PUNE'>('ALL');
  const [metric, setMetric] = useState<MetricKey>('turbidity_ntu');
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getOverview(origin)
      .then((res) => {
        if (active) {
          setData(res);
          setError(null);
        }
      })
      .catch((e: Error) => {
        if (active) setError(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [origin]);

  if (loading && !data) {
    return <div className="p-8 text-sm text-slate-500">Loading AquaSense AI overview...</div>;
  }

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
        Failed to load dashboard data: {error}
      </div>
    );
  }

  if (!data) return null;

  const metricMeta: Record<MetricKey, { label: string; unit: string; color: string }> = {
    ph: { label: 'pH Level', unit: 'pH', color: '#0f2942' },
    tds_mg_l: { label: 'Total Dissolved Solids', unit: 'mg/L', color: '#0d9488' },
    turbidity_ntu: { label: 'Turbidity', unit: 'NTU', color: '#d97706' },
  };

  return (
    <div className="space-y-6">
      {/* Header & Origin Filter */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Overview Dashboard</h2>
          <p className="text-sm text-slate-600">
            Live water-quality telemetry & risk summary from SQLite database ({data.manual_samples} manual,{' '}
            {data.demo_samples} Pune demo).
          </p>
        </div>

        <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-white p-1">
          {(
            [
              ['ALL', 'All Records'],
              ['USER_MANUAL', 'Manual Only'],
              ['DEMO_PUNE', 'Demo Pune Only'],
            ] as const
          ).map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => setOrigin(val)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                origin === val
                  ? 'bg-navy-900 text-white'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium uppercase tracking-wide text-slate-500">
            <span>Total Samples Analysed</span>
            <FlaskConical className="h-4 w-4 text-teal-600" />
          </div>
          <div className="mt-2 text-3xl font-bold text-navy-900 tabular-nums">{data.total_samples}</div>
          <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-600">
            <span className="rounded bg-teal-50 px-2 py-0.5 text-teal-800 tabular-nums">
              Safe: {data.status_counts['Safe'] ?? 0}
            </span>
            <span className="rounded bg-amber-50 px-2 py-0.5 text-amber-800 tabular-nums">
              Moderate: {data.status_counts['Moderate Risk'] ?? 0}
            </span>
            <span className="rounded bg-rose-50 px-2 py-0.5 text-rose-800 tabular-nums">
              High Risk: {data.status_counts['High Risk'] ?? 0}
            </span>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium uppercase tracking-wide text-slate-500">
            <span>Latest Assessment</span>
            <CheckCircle2 className="h-4 w-4 text-navy-700" />
          </div>
          {data.latest_assessment ? (
            <div className="mt-2 space-y-1.5">
              <div className="flex items-center gap-2">
                <StatusBadge status={data.latest_assessment.assessment_status} />
                <OriginBadge origin={data.latest_assessment.data_origin} />
              </div>
              <div className="truncate text-sm font-semibold text-slate-800">
                {data.latest_assessment.location_label}
              </div>
              <div className="text-xs text-slate-500">
                {data.latest_assessment.sample_code} · {data.latest_assessment.water_source} ·{' '}
                {new Date(data.latest_assessment.predicted_at).toLocaleString()}
              </div>
            </div>
          ) : (
            <div className="mt-3 text-sm text-slate-500">No samples recorded under this filter.</div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium uppercase tracking-wide text-slate-500">
            <span>Average pH & TDS</span>
            <Droplet className="h-4 w-4 text-teal-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-4">
            <div>
              <div className="text-2xl font-bold text-navy-900 tabular-nums">
                {data.averages.ph !== null ? data.averages.ph.toFixed(2) : '—'}
              </div>
              <div className="text-xs text-slate-500">Avg pH (6.5–8.5)</div>
            </div>
            <div className="h-8 w-px bg-slate-200" />
            <div>
              <div className="text-2xl font-bold text-navy-900 tabular-nums">
                {data.averages.tds_mg_l !== null ? `${data.averages.tds_mg_l.toFixed(0)}` : '—'}
              </div>
              <div className="text-xs text-slate-500">Avg TDS mg/L</div>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium uppercase tracking-wide text-slate-500">
            <span>Average Turbidity</span>
            <Gauge className="h-4 w-4 text-amber-600" />
          </div>
          <div className="mt-2 text-3xl font-bold text-navy-900 tabular-nums">
            {data.averages.turbidity_ntu !== null ? `${data.averages.turbidity_ntu.toFixed(2)} NTU` : '—'}
          </div>
          <div className="mt-2 text-xs text-slate-500">
            BIS IS 10500:2012: ≤ 1.0 NTU acceptable, ≤ 5.0 NTU permissible
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Trend Chart */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <div className="mb-4 flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
            <div>
              <h3 className="text-sm font-semibold text-navy-900">Water-Quality Parameter Trends</h3>
              <p className="text-xs text-slate-500">
                Chronological readings across stored samples ({metricMeta[metric].label})
              </p>
            </div>
            <div className="flex gap-1 rounded-lg bg-slate-100 p-1">
              {(['turbidity_ntu', 'ph', 'tds_mg_l'] as MetricKey[]).map((k) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setMetric(k)}
                  className={`rounded px-2.5 py-1 text-xs font-medium ${
                    metric === k ? 'bg-white text-navy-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {k === 'turbidity_ntu' ? 'Turbidity' : k === 'ph' ? 'pH' : 'TDS'}
                </button>
              ))}
            </div>
          </div>
          <div className="h-64">
            {data.trend_series.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.trend_series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#64748b' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey={metric}
                    name={`${metricMeta[metric].label} (${metricMeta[metric].unit})`}
                    stroke={metricMeta[metric].color}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-slate-400">
                No trend records available for this filter.
              </div>
            )}
          </div>
        </div>

        {/* Distribution by Location */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4">
            <h3 className="text-sm font-semibold text-navy-900">Samples by Location</h3>
            <p className="text-xs text-slate-500">Pune pilot localities & custom stations</p>
          </div>
          <div className="h-64">
            {data.location_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.location_distribution} layout="vertical" margin={{ left: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: '#64748b' }} />
                  <YAxis
                    type="category"
                    dataKey="locality"
                    width={110}
                    tick={{ fontSize: 11, fill: '#334155' }}
                  />
                  <Tooltip />
                  <Bar dataKey="count" name="Samples" fill="#0d9488" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-slate-400">
                No location distribution yet.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Alerts & Quick Actions */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              <h3 className="text-sm font-semibold text-navy-900">Recent Water-Quality Alerts</h3>
            </div>
            <Link
              to="/alerts"
              className="inline-flex items-center gap-1 text-xs font-medium text-teal-700 hover:text-teal-800"
            >
              View all alerts <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {data.recent_alerts.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {data.recent_alerts.map((a) => (
                <div key={a.id} className="flex flex-col justify-between gap-2 py-2.5 sm:flex-row sm:items-center">
                  <div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                          a.severity === 'Critical'
                            ? 'bg-rose-100 text-rose-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {a.severity}
                      </span>
                      <span className="text-xs font-semibold text-slate-800">
                        {a.parameter}: {a.observed_value} {a.unit}
                      </span>
                      <span className="text-xs text-slate-500">· {a.location_label}</span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{a.message}</p>
                  </div>
                  <div className="shrink-0 text-[11px] text-slate-400 tabular-nums">
                    {new Date(a.created_at).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-6 text-center text-sm text-slate-400">No alerts recorded.</p>
          )}
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-navy-900 p-5 text-white shadow-sm">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-teal-600/20 px-2.5 py-1 text-xs font-medium text-teal-200">
              <Thermometer className="h-3.5 w-3.5" /> Manual Water Assessment
            </div>
            <h3 className="mt-3 text-lg font-bold">Test a New Water Sample</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
              Enter pH, TDS, turbidity, and temperature for any Pune locality or custom station to evaluate risk
              against BIS IS 10500:2012 & WHO standards and save to history.
            </p>
          </div>
          <div className="mt-5 flex flex-col gap-2">
            <Link
              to="/predict"
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-700"
            >
              Open Sample Assessment Form <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/pune-monitoring"
              className="inline-flex items-center justify-center rounded-lg border border-navy-700 bg-navy-800 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-navy-700"
            >
              Explore Pune Pilot Map
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
