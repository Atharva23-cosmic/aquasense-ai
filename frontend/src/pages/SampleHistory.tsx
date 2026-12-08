import React, { useEffect, useState } from 'react';
import { Download, Search } from 'lucide-react';
import { api } from '../api/client';
import { OriginBadge, StatusBadge } from '../components/Badges';
import type { SampleRecord } from '../types/api';

export const SampleHistory: React.FC = () => {
  const [samples, setSamples] = useState<SampleRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 15;

  const [search, setSearch] = useState('');
  const [waterSource, setWaterSource] = useState('');
  const [status, setStatus] = useState('');
  const [origin, setOrigin] = useState('ALL');
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getSamples({
        search,
        water_source: waterSource,
        status,
        data_origin: origin,
        page,
        page_size: pageSize,
      });
      setSamples(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load().catch(() => {});
  }, [page, waterSource, status, origin]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    load().catch(() => {});
  };

  const exportUrl = api.getExportUrl({
    search,
    water_source: waterSource,
    status,
    data_origin: origin,
  });

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Sample History & Export</h2>
          <p className="text-sm text-slate-600">
            Searchable repository of stored manual assessments and Pune demonstration water samples.
          </p>
        </div>

        <a
          href={exportUrl}
          download="aquasense_samples_export.csv"
          className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700"
        >
          <Download className="h-4 w-4" /> Export Filtered CSV
        </a>
      </div>

      {/* Filters */}
      <form
        onSubmit={handleSearchSubmit}
        className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5"
      >
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search sample ID, locality, or source..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
          />
        </div>

        <select
          value={waterSource}
          onChange={(e) => {
            setPage(1);
            setWaterSource(e.target.value);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Sources</option>
          <option value="Tap">Tap</option>
          <option value="Borewell">Borewell</option>
          <option value="Well">Well</option>
          <option value="River">River</option>
          <option value="Other">Other</option>
        </select>

        <select
          value={status}
          onChange={(e) => {
            setPage(1);
            setStatus(e.target.value);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Risk Statuses</option>
          <option value="Safe">Safe</option>
          <option value="Moderate Risk">Moderate Risk</option>
          <option value="High Risk">High Risk</option>
          <option value="Assessment Unavailable">Assessment Unavailable</option>
        </select>

        <div className="flex gap-2">
          <select
            value={origin}
            onChange={(e) => {
              setPage(1);
              setOrigin(e.target.value);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="ALL">All Origins</option>
            <option value="USER_MANUAL">Manual Entry Only</option>
            <option value="DEMO_PUNE">Demo Pune Only</option>
          </select>
          <button
            type="submit"
            className="rounded-lg bg-navy-900 px-3 py-2 text-xs font-semibold text-white hover:bg-navy-800"
          >
            Filter
          </button>
        </div>
      </form>

      {/* Data Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th className="px-4 py-3">Sample ID</th>
                <th className="px-4 py-3">Date & Time</th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3 text-right">pH</th>
                <th className="px-4 py-3 text-right">TDS (mg/L)</th>
                <th className="px-4 py-3 text-right">Turb (NTU)</th>
                <th className="px-4 py-3 text-right">Temp (°C)</th>
                <th className="px-4 py-3">Assessment</th>
                <th className="px-4 py-3">Origin</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && samples.length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
                    Loading records...
                  </td>
                </tr>
              ) : samples.length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
                    No water samples match the active filters.
                  </td>
                </tr>
              ) : (
                samples.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-semibold text-navy-900 tabular-nums">{s.sample_code}</td>
                    <td className="px-4 py-3 text-slate-500 tabular-nums">
                      {new Date(s.collected_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-800">{s.location_label}</td>
                    <td className="px-4 py-3 text-slate-600">{s.water_source}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{s.ph.toFixed(2)}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{s.tds_mg_l.toFixed(1)}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{s.turbidity_ntu.toFixed(2)}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{s.temperature_c.toFixed(1)}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={s.prediction?.assessment_status ?? 'Assessment Unavailable'} />
                    </td>
                    <td className="px-4 py-3">
                      <OriginBadge origin={s.data_origin} />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
          <span>
            Showing {samples.length} of {total} record(s)
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded border border-slate-300 bg-white px-2.5 py-1 disabled:opacity-40"
            >
              Previous
            </button>
            <span className="tabular-nums">
              Page {page} / {totalPages}
            </span>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
              className="rounded border border-slate-300 bg-white px-2.5 py-1 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
