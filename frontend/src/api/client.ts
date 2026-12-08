import type {
  AlertItem,
  DashboardOverview,
  LocationItem,
  LocationTrendsResponse,
  ModelPerformanceResponse,
  SampleAssessRequest,
  SampleAssessResponse,
  SampleListResponse,
  SensorStatusResponse,
} from '../types/api';

const API_BASE = '/api/v1';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (typeof err.detail === 'string') detail = err.detail;
      else if (Array.isArray(err.detail)) {
        detail = err.detail.map((e: { loc?: string[]; msg?: string }) => `${e.loc?.slice(-1)[0] ?? 'field'}: ${e.msg}`).join('; ');
      }
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: (origin = 'ALL') =>
    request<DashboardOverview>(`/dashboard/overview?origin=${encodeURIComponent(origin)}`),

  assessSample: (payload: SampleAssessRequest) =>
    request<SampleAssessResponse>('/predictions/assess', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getSamples: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') qs.set(k, String(v));
    });
    return request<SampleListResponse>(`/samples?${qs.toString()}`);
  },

  getExportUrl: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') qs.set(k, String(v));
    });
    return `${API_BASE}/samples/export?${qs.toString()}`;
  },

  getLocations: (puneOnly = false, origin = 'ALL') =>
    request<LocationItem[]>(`/locations?pune_only=${puneOnly}&origin=${encodeURIComponent(origin)}`),

  createLocation: (payload: {
    region: string;
    locality_name: string;
    latitude?: number | null;
    longitude?: number | null;
    is_pune_pilot: boolean;
  }) =>
    request<LocationItem>('/locations', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getLocationTrends: (locationId: number) =>
    request<LocationTrendsResponse>(`/locations/${locationId}/trends`),

  getAlerts: (params: Record<string, string | number | boolean | undefined> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') qs.set(k, String(v));
    });
    return request<AlertItem[]>(`/alerts?${qs.toString()}`);
  },

  acknowledgeAlert: (alertId: number) =>
    request<{ id: number; is_acknowledged: boolean }>(`/alerts/${alertId}/acknowledge`, {
      method: 'PATCH',
    }),

  getSensorsStatus: () => request<SensorStatusResponse>('/sensors/status'),

  getModelPerformance: () => request<ModelPerformanceResponse>('/model/performance'),
};
