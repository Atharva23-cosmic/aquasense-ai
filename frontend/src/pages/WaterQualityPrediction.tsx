import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, FlaskConical, Info, ShieldAlert } from 'lucide-react';
import { api } from '../api/client';
import { ParamStatusBadge, StatusBadge } from '../components/Badges';
import type { LocationItem, SampleAssessResponse, WaterSource } from '../types/api';

const WATER_SOURCES: WaterSource[] = ['Tap', 'Borewell', 'Well', 'River', 'Other'];

export const WaterQualityPrediction: React.FC = () => {
  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [ph, setPh] = useState('7.2');
  const [tds, setTds] = useState('260');
  const [turbidity, setTurbidity] = useState('0.8');
  const [temperature, setTemperature] = useState('24.0');
  const [waterSource, setWaterSource] = useState<WaterSource>('Tap');
  const [useCustomLocation, setUseCustomLocation] = useState(false);
  const [selectedLocId, setSelectedLocId] = useState<string>('');
  const [customRegion, setCustomRegion] = useState('Pune, Maharashtra');
  const [customLocality, setCustomLocality] = useState('');
  const [customLat, setCustomLat] = useState('');
  const [customLon, setCustomLon] = useState('');
  const [saveToDb, setSaveToDb] = useState(true);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SampleAssessResponse | null>(null);

  useEffect(() => {
    api
      .getLocations(false, 'ALL')
      .then((locs) => {
        setLocations(locs);
        if (locs.length > 0) setSelectedLocId(String(locs[0].id));
      })
      .catch(() => {
        // handled cleanly if empty
      });
  }, []);

  const applyTestPreset = (preset: 'safe' | 'moderate' | 'high') => {
    if (preset === 'safe') {
      setPh('7.25');
      setTds('220');
      setTurbidity('0.7');
      setTemperature('23.5');
      setWaterSource('Tap');
    } else if (preset === 'moderate') {
      setPh('7.70');
      setTds('780');
      setTurbidity('2.8');
      setTemperature('27.0');
      setWaterSource('Borewell');
    } else {
      setPh('5.80');
      setTds('2240');
      setTurbidity('9.4');
      setTemperature('33.2');
      setWaterSource('River');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const parsedPh = Number(ph);
    const parsedTds = Number(tds);
    const parsedTurb = Number(turbidity);
    const parsedTemp = Number(temperature);

    if ([parsedPh, parsedTds, parsedTurb, parsedTemp].some((v) => Number.isNaN(v))) {
      setError('Please enter valid numeric readings for all four parameters.');
      return;
    }

    const chosenLoc = locations.find((l) => String(l.id) === selectedLocId);
    const locality = useCustomLocation ? customLocality.trim() : chosenLoc?.locality_name ?? 'Shivajinagar';
    const region = useCustomLocation ? customRegion.trim() : chosenLoc?.region ?? 'Pune, Maharashtra';

    if (!locality) {
      setError('Please enter a locality name.');
      return;
    }

    setSubmitting(true);
    try {
      const resp = await api.assessSample({
        ph: parsedPh,
        tds_mg_l: parsedTds,
        turbidity_ntu: parsedTurb,
        temperature_c: parsedTemp,
        water_source: waterSource,
        location_id: !useCustomLocation && chosenLoc ? chosenLoc.id : null,
        region,
        locality_name: locality,
        latitude: useCustomLocation && customLat ? Number(customLat) : chosenLoc?.latitude ?? null,
        longitude: useCustomLocation && customLon ? Number(customLon) : chosenLoc?.longitude ?? null,
        save_to_db: saveToDb,
      });
      setResult(resp);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Assessment request failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Water Quality Prediction & Assessment</h2>
          <p className="text-sm text-slate-600">
            Enter manual water sample measurements to evaluate parameter compliance and water-quality risk.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => applyTestPreset('safe')}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Test Input: Normal Tap
          </button>
          <button
            type="button"
            onClick={() => applyTestPreset('moderate')}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Test Input: Moderate Borewell
          </button>
          <button
            type="button"
            onClick={() => applyTestPreset('high')}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Test Input: High Risk River
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Input Form */}
        <form
          onSubmit={handleSubmit}
          className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-5"
        >
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <FlaskConical className="h-4 w-4 text-teal-600" />
            <h3 className="text-sm font-semibold text-navy-900">Manual Water Sample Entry</h3>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-slate-700">pH (pH scale, 0–14)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="14"
                required
                value={ph}
                onChange={(e) => setPh(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700">TDS (mg/L)</label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="50000"
                required
                value={tds}
                onChange={(e) => setTds(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700">Turbidity (NTU)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="1000"
                required
                value={turbidity}
                onChange={(e) => setTurbidity(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700">Temperature (°C)</label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="70"
                required
                value={temperature}
                onChange={(e) => setTemperature(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700">Water Source</label>
            <select
              value={waterSource}
              onChange={(e) => setWaterSource(e.target.value as WaterSource)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            >
              {WATER_SOURCES.map((src) => (
                <option key={src} value={src}>
                  {src}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-navy-900">Sample Location</span>
              <label className="flex items-center gap-1.5 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={useCustomLocation}
                  onChange={(e) => setUseCustomLocation(e.target.checked)}
                />
                Enter custom locality
              </label>
            </div>

            {!useCustomLocation ? (
              <div>
                <label className="block text-xs text-slate-600">Pune Pilot / Saved Locality</label>
                <select
                  value={selectedLocId}
                  onChange={(e) => setSelectedLocId(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
                >
                  {locations.map((loc) => (
                    <option key={loc.id} value={loc.id}>
                      {loc.locality_name} ({loc.region})
                    </option>
                  ))}
                </select>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <input
                  type="text"
                  placeholder="Locality (e.g., Wakad)"
                  value={customLocality}
                  onChange={(e) => setCustomLocality(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                />
                <input
                  type="text"
                  placeholder="Region (e.g., Pune, Maharashtra)"
                  value={customRegion}
                  onChange={(e) => setCustomRegion(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                />
                <input
                  type="number"
                  step="0.0001"
                  placeholder="Latitude (optional)"
                  value={customLat}
                  onChange={(e) => setCustomLat(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                />
                <input
                  type="number"
                  step="0.0001"
                  placeholder="Longitude (optional)"
                  value={customLon}
                  onChange={(e) => setCustomLon(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                />
              </div>
            )}
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-700">
            <input
              type="checkbox"
              checked={saveToDb}
              onChange={(e) => setSaveToDb(e.target.checked)}
            />
            Save sample, assessment, and threshold alerts to SQLite database
          </label>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-50"
          >
            {submitting ? 'Analysing Water Sample...' : 'Run Water-Quality Assessment'}
          </button>
        </form>

        {/* Results Panel */}
        <div className="space-y-4 lg:col-span-7">
          {!result ? (
            <div className="flex h-full min-h-[360px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
              <FlaskConical className="h-10 w-10 text-slate-300" />
              <h3 className="mt-3 text-sm font-semibold text-slate-700">
                Submit a Sample to View Assessment
              </h3>
              <p className="mt-1 max-w-md text-xs text-slate-500">
                Results display BIS IS 10500:2012 & WHO parameter comparisons, abnormal indicators, honest ML
                benchmark status, and persistence confirmation.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Primary Assessment Card */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
                      Water-Quality Risk Assessment (BIS / WHO Standards)
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-2.5">
                      <StatusBadge status={result.prediction.assessment_status} />
                      {result.saved && result.sample && (
                        <span className="inline-flex items-center gap-1 rounded bg-teal-50 px-2.5 py-0.5 text-xs font-medium text-teal-800">
                          <CheckCircle2 className="h-3.5 w-3.5" /> Saved as {result.sample.sample_code}
                          {result.alerts_triggered > 0 && ` · ${result.alerts_triggered} alert(s) triggered`}
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="text-right text-xs text-slate-500">
                    <div>{new Date(result.prediction.predicted_at).toLocaleString()}</div>
                    <div className="mt-0.5 font-medium text-slate-700">
                      {result.sample ? result.sample.location_label : `${useCustomLocation ? customLocality : locations.find((l) => String(l.id) === selectedLocId)?.locality_name ?? 'Pune'}`}
                    </div>
                  </div>
                </div>

                <p className="mt-3 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-700">
                  {result.prediction.explanation_text}
                </p>

                {/* Honest ML Status Row */}
                <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-[11px] font-semibold uppercase text-slate-500">
                      Certified ML Potability Classification
                    </div>
                    <div className="mt-1">
                      <StatusBadge status={result.prediction.ml_potability_status} />
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Dataset lacks certified lab potability labels; see Model Performance for audit proof.
                    </p>
                  </div>

                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-[11px] font-semibold uppercase text-slate-500">
                      Synthetic CSV WQI-Band Benchmark (Advisory)
                    </div>
                    <div className="mt-1 text-xs font-semibold text-navy-900">
                      {result.prediction.ml_benchmark_band ?? 'Unavailable'}
                      {result.prediction.ml_benchmark_confidence !== null &&
                        ` (${(result.prediction.ml_benchmark_confidence * 100).toFixed(1)}%)`}
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      RF/XGBoost experimental output trained on CSV synthetic WQI bands only.
                    </p>
                  </div>
                </div>

                <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{result.prediction.disclaimer}</span>
                </div>
              </div>

              {/* Parameter Breakdown */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="mb-3 flex items-center gap-2">
                  <Info className="h-4 w-4 text-teal-600" />
                  <h3 className="text-sm font-semibold text-navy-900">
                    Individual Parameter Analysis & Reference Ranges
                  </h3>
                </div>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {result.prediction.parameter_checks.map((chk) => (
                    <div key={chk.parameter} className="rounded-lg border border-slate-200 p-3.5">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-navy-900">{chk.label}</span>
                        <ParamStatusBadge status={chk.status} />
                      </div>
                      <div className="mt-1.5 text-xl font-bold text-slate-900 tabular-nums">
                        {chk.observed_value}{' '}
                        <span className="text-xs font-normal text-slate-500">{chk.unit}</span>
                      </div>
                      <div className="mt-1 text-[11px] font-medium text-slate-600">
                        Reference: {chk.reference_range}
                      </div>
                      <div className="text-[11px] text-slate-400">Source: {chk.source}</div>
                      <p className="mt-2 text-xs text-slate-600">{chk.explanation}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
