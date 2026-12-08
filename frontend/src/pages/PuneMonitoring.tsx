import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Info, MapPin, Plus } from 'lucide-react';
import {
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
import type { LocationItem, LocationTrendsResponse, SampleRecord } from '../types/api';

const STATUS_COLOR: Record<string, string> = {
  Safe: '#0d9488',
  'Moderate Risk': '#d97706',
  'High Risk': '#e11d48',
  'Assessment Unavailable': '#64748b',
};

export const PuneMonitoring: React.FC = () => {
  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [selectedLocId, setSelectedLocId] = useState<number | null>(null);
  const [originFilter, setOriginFilter] = useState<'ALL' | 'USER_MANUAL' | 'DEMO_PUNE'>('ALL');
  const [trends, setTrends] = useState<LocationTrendsResponse | null>(null);
  const [samples, setSamples] = useState<SampleRecord[]>([]);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newLocName, setNewLocName] = useState('');
  const [newLat, setNewLat] = useState('18.5204');
  const [newLon, setNewLon] = useState('73.8567');
  const [formMsg, setFormMsg] = useState<string | null>(null);

  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);

  const loadLocations = async () => {
    const locs = await api.getLocations(true, originFilter);
    setLocations(locs);
    if (locs.length > 0 && (selectedLocId === null || !locs.some((l) => l.id === selectedLocId))) {
      setSelectedLocId(locs[0].id);
    }
  };

  useEffect(() => {
    loadLocations().catch(() => {});
  }, [originFilter]);

  useEffect(() => {
    if (selectedLocId === null) return;
    api.getLocationTrends(selectedLocId).then(setTrends).catch(() => setTrends(null));
    api
      .getSamples({ location_id: selectedLocId, data_origin: originFilter, page_size: 25 })
      .then((res) => setSamples(res.items))
      .catch(() => setSamples([]));
  }, [selectedLocId, originFilter]);

  // Initialize Leaflet Map once
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;
    const map = L.map(mapContainerRef.current).setView([18.5204, 73.8567], 11);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);
    const layer = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;
    markersLayerRef.current = layer;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
      markersLayerRef.current = null;
    };
  }, []);

  // Update markers whenever locations or selection changes
  useEffect(() => {
    const layer = markersLayerRef.current;
    if (!layer) return;
    layer.clearLayers();

    locations.forEach((loc) => {
      if (loc.latitude === null || loc.longitude === null) return;
      const color = loc.latest_status ? STATUS_COLOR[loc.latest_status] ?? '#64748b' : '#64748b';
      const isSelected = loc.id === selectedLocId;

      const marker = L.circleMarker([loc.latitude, loc.longitude], {
        radius: isSelected ? 11 : 8,
        color: isSelected ? '#0f2942' : '#ffffff',
        weight: isSelected ? 3 : 2,
        fillColor: color,
        fillOpacity: 0.9,
      });

      marker.bindPopup(
        `<div style="font-family: Inter, sans-serif; font-size: 12px;">
          <strong>${loc.locality_name}</strong><br/>
          Samples: ${loc.sample_count}<br/>
          Latest Status: <strong>${loc.latest_status ?? 'No samples'}</strong>
        </div>`
      );
      marker.on('click', () => setSelectedLocId(loc.id));
      marker.addTo(layer);
    });
  }, [locations, selectedLocId]);

  const handleAddLocality = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormMsg(null);
    try {
      const created = await api.createLocation({
        region: 'Pune, Maharashtra',
        locality_name: newLocName.trim(),
        latitude: newLat ? Number(newLat) : null,
        longitude: newLon ? Number(newLon) : null,
        is_pune_pilot: true,
      });
      setNewLocName('');
      setShowAddForm(false);
      await loadLocations();
      setSelectedLocId(created.id);
    } catch (err) {
      setFormMsg(err instanceof Error ? err.message : 'Failed to create locality');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Pune Pilot Location Monitoring</h2>
          <p className="text-sm text-slate-600">
            Geospatial tracking across curated Pune localities with verified coordinates and sample origin provenance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-white p-1">
            {(
              [
                ['ALL', 'All'],
                ['USER_MANUAL', 'Manual'],
                ['DEMO_PUNE', 'Demo Pune'],
              ] as const
            ).map(([val, label]) => (
              <button
                key={val}
                type="button"
                onClick={() => setOriginFilter(val)}
                className={`rounded px-2.5 py-1 text-xs font-medium ${
                  originFilter === val ? 'bg-navy-900 text-white' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => setShowAddForm((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700"
          >
            <Plus className="h-3.5 w-3.5" /> Add Locality
          </button>
        </div>
      </div>

      {/* Data Provenance Warning */}
      <div className="flex items-start gap-2.5 rounded-xl border border-navy-100 bg-navy-50 p-3.5 text-xs text-navy-900">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-navy-700" />
        <div>
          <strong>Dataset Coordinate Validation Guardrail:</strong> In{' '}
          <code>waterborne_disease_dataset.csv</code>, 1,697 rows are labelled <code>district="Pune"</code>, but only{' '}
          <strong>99 / 1,697 (5.83%)</strong> fall inside Pune&apos;s actual geographic bounding box (the rest scatter
          uniformly across Maharashtra). Unverified CSV rows are excluded from this map; markers below represent curated
          Pune pilot localities with clearly badged <code>Demo Pune</code> and <code>Manual Entry</code> records.
        </div>
      </div>

      {showAddForm && (
        <form
          onSubmit={handleAddLocality}
          className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-4"
        >
          <input
            type="text"
            required
            placeholder="Pune Locality Name (e.g., Viman Nagar)"
            value={newLocName}
            onChange={(e) => setNewLocName(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          />
          <input
            type="number"
            step="0.0001"
            placeholder="Latitude"
            value={newLat}
            onChange={(e) => setNewLat(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex gap-2">
            <input
              type="number"
              step="0.0001"
              placeholder="Longitude"
              value={newLon}
              onChange={(e) => setNewLon(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="shrink-0 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800"
            >
              Save
            </button>
          </div>
          {formMsg && <div className="text-xs text-rose-700 sm:col-span-4">{formMsg}</div>}
        </form>
      )}

      {/* Map + Locality List */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-7">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-navy-900">
              <MapPin className="h-4 w-4 text-teal-600" /> Pune Monitoring Map
            </div>
            <div className="flex items-center gap-3 text-[11px] text-slate-600">
              <span className="flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-full bg-teal-600" /> Safe
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> Moderate
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-600" /> High Risk
              </span>
            </div>
          </div>
          <div ref={mapContainerRef} className="h-[380px] w-full" />
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-5">
          <h3 className="mb-3 text-sm font-semibold text-navy-900">
            Locality Sample Counts ({locations.length})
          </h3>
          <div className="max-h-[340px] space-y-2 overflow-y-auto pr-1">
            {locations.map((loc) => (
              <button
                key={loc.id}
                type="button"
                onClick={() => setSelectedLocId(loc.id)}
                className={`flex w-full items-center justify-between rounded-lg border p-3 text-left transition-colors ${
                  loc.id === selectedLocId
                    ? 'border-teal-600 bg-teal-50/50'
                    : 'border-slate-200 hover:bg-slate-50'
                }`}
              >
                <div>
                  <div className="text-sm font-semibold text-navy-900">{loc.locality_name}</div>
                  <div className="text-[11px] text-slate-500 tabular-nums">
                    {loc.latitude?.toFixed(4) ?? '—'}, {loc.longitude?.toFixed(4) ?? '—'} ·{' '}
                    {loc.sample_count} sample(s)
                  </div>
                </div>
                <div>
                  {loc.latest_status ? (
                    <StatusBadge status={loc.latest_status} />
                  ) : (
                    <span className="text-xs text-slate-400">No samples</span>
                  )}
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Selected Locality Trends & Sample Details */}
      {trends && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-6">
            <h3 className="text-sm font-semibold text-navy-900">
              Water-Quality Trend — {trends.location.locality_name}
            </h3>
            <p className="mb-4 text-xs text-slate-500">
              {trends.sufficient_for_trend
                ? `Showing ${trends.points.length} chronological sample(s).`
                : 'At least 2 samples are required to display a trend line.'}
            </p>
            {trends.sufficient_for_trend ? (
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={trends.points.map((p) => ({
                      ...p,
                      timeLabel: new Date(p.collected_at).toLocaleDateString(),
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="timeLabel" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="turbidity_ntu" name="Turbidity (NTU)" stroke="#d97706" strokeWidth={2} />
                    <Line type="monotone" dataKey="ph" name="pH" stroke="#0f2942" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="flex h-40 items-center justify-center rounded-lg border border-dashed border-slate-200 text-xs text-slate-400">
                Insufficient verified/demo samples for trend plot at this locality.
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-6">
            <h3 className="mb-3 text-sm font-semibold text-navy-900">
              Samples at {trends.location.locality_name}
            </h3>
            {samples.length > 0 ? (
              <div className="max-h-60 space-y-2 overflow-y-auto">
                {samples.map((s) => (
                  <div key={s.id} className="rounded-lg border border-slate-200 p-3 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-navy-900">{s.sample_code}</span>
                        <OriginBadge origin={s.data_origin} />
                      </div>
                      <StatusBadge status={s.prediction?.assessment_status ?? 'Assessment Unavailable'} />
                    </div>
                    <div className="mt-1.5 text-slate-600 tabular-nums">
                      {s.water_source} · pH {s.ph} · TDS {s.tds_mg_l} mg/L · Turb {s.turbidity_ntu} NTU ·{' '}
                      {s.temperature_c} °C
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-400">No samples recorded under current filter.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
