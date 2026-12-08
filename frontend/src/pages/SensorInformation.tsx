import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Cpu, Unplug } from 'lucide-react';
import { api } from '../api/client';
import type { SensorStatusResponse } from '../types/api';

export const SensorInformation: React.FC = () => {
  const [data, setData] = useState<SensorStatusResponse | null>(null);

  useEffect(() => {
    api.getSensorsStatus().then(setData).catch(() => {});
  }, []);

  if (!data) {
    return <div className="p-8 text-sm text-slate-500">Loading sensor specifications...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900">Sensor Information & Hardware Readiness</h2>
        <p className="text-sm text-slate-600">
          Phase-1 software specifications for the four core monitoring parameters prior to Phase-2 ESP32 integration.
        </p>
      </div>

      {/* Explicit Connection Status Card */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-amber-200 bg-amber-50 p-5 sm:flex-row sm:items-center">
        <div className="flex items-start gap-3">
          <div className="rounded-lg bg-amber-100 p-2.5 text-amber-800">
            <Unplug className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-semibold uppercase tracking-wide text-amber-800">
              {data.hardware_platform}
            </div>
            <div className="mt-1 text-base font-bold text-amber-950">{data.connection_status}</div>
            <p className="mt-1 max-w-2xl text-xs text-amber-900">{data.phase_note}</p>
          </div>
        </div>

        <Link
          to="/predict"
          className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-navy-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-navy-800"
        >
          Enter Readings Manually <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {/* Four Planned Parameters */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {data.parameters.map((p) => (
          <div key={p.parameter} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="rounded-lg bg-navy-50 p-2 text-navy-800">
                  <Cpu className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-navy-900">{p.label}</h3>
                  <div className="text-xs text-slate-500">Unit: {p.unit}</div>
                </div>
              </div>
              <span className="rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
                {p.current_mode}
              </span>
            </div>

            <dl className="mt-4 space-y-2 border-t border-slate-100 pt-3 text-xs">
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Planned Transducer</dt>
                <dd className="text-right font-medium text-slate-800">{p.planned_sensor}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Operating Range</dt>
                <dd className="text-right font-medium text-slate-800 tabular-nums">{p.operating_range}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Reference Limit</dt>
                <dd className="text-right font-medium text-teal-800">{p.reference_limit}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Hardware Status</dt>
                <dd className="text-right font-semibold text-amber-700">{p.connection_status}</dd>
              </div>
            </dl>
          </div>
        ))}
      </div>
    </div>
  );
};
