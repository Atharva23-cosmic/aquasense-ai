-- =============================================================================
-- AquaSense AI — Production Supabase / PostgreSQL Schema (Phase 1 + Phase 2 Ready)
-- Target: PostgreSQL 17 (Supabase)
-- =============================================================================

-- 1. Extensions & Private Security Schema
create schema if not exists extensions;
create schema if not exists private;

create extension if not exists postgis with schema extensions;
create extension if not exists pg_trgm with schema extensions;
create extension if not exists pgcrypto with schema extensions;

-- Atomic sequence for concurrency-safe sample codes (AQ-2026-0001, ...)
create sequence if not exists public.water_sample_code_seq
  start with 1
  increment by 1
  no minvalue
  no maxvalue
  cache 1;

-- =============================================================================
-- SECTION A: USERS & ROLE-BASED ACCESS CONTROL (Aligned with UML Admin/User)
-- =============================================================================
create table if not exists public.user_profiles (
  id uuid primary key,
  full_name text not null,
  email text not null unique,
  role text not null default 'analyst'
    check (role in ('admin', 'analyst', 'viewer')),
  organization text not null default 'Trinity College of Engineering and Research, Pune',
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Helper in private schema (never exposed via PostgREST) for optimized RLS role checks
create or replace function private.current_user_role()
returns text
language sql
stable
security definer
set search_path = ''
as $$
  select role from public.user_profiles
  where id = (select auth.uid()) and is_active = true
  limit 1;
$$;

revoke all on function private.current_user_role() from public;
grant execute on function private.current_user_role() to authenticated, service_role;

-- =============================================================================
-- SECTION B: GEOSPATIAL SAMPLE LOCATIONS (Pune Pilot + Verified Bounding Box)
-- =============================================================================
create table if not exists public.sample_locations (
  id bigint generated always as identity primary key,
  region text not null default 'Pune, Maharashtra',
  locality_name text not null,
  ward_code text,
  latitude double precision check (latitude is null or (latitude between -90.0 and 90.0)),
  longitude double precision check (longitude is null or (longitude between -180.0 and 180.0)),
  location_point extensions.geography(Point, 4326),
  is_pune_pilot boolean not null default true,
  is_verified_geo boolean not null default false,
  location_origin text not null default 'CURATED_PUNE'
    check (location_origin in ('CURATED_PUNE', 'USER_CUSTOM')),
  created_by uuid references public.user_profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  constraint sample_locations_region_locality_uniq unique (region, locality_name)
);

-- =============================================================================
-- SECTION C: HARDWARE & SENSOR REGISTRY (Phase 2 ESP32 Ready)
-- =============================================================================
create table if not exists public.sensor_devices (
  id bigint generated always as identity primary key,
  device_code text not null unique,
  location_id bigint references public.sample_locations(id) on delete set null,
  microcontroller text not null default 'ESP32',
  telemetry_mode text not null default 'Manual'
    check (telemetry_mode in ('Manual', 'Wi-Fi', 'LoRa', 'Offline-SD')),
  connection_status text not null default 'Not Connected – Hardware Integration Pending'
    check (connection_status in ('Not Connected – Hardware Integration Pending', 'Online', 'Offline', 'Maintenance')),
  firmware_version text,
  battery_voltage double precision,
  last_heartbeat_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.sensor_calibrations (
  id bigint generated always as identity primary key,
  device_id bigint not null references public.sensor_devices(id) on delete cascade,
  parameter text not null check (parameter in ('ph', 'tds_mg_l', 'turbidity_ntu', 'temperature_c', 'dissolved_oxygen_mg_l')),
  offset_value double precision not null default 0.0,
  slope_factor double precision not null default 1.0,
  calibrated_at timestamptz not null default now(),
  next_due_at timestamptz,
  calibrated_by uuid references public.user_profiles(id) on delete set null,
  notes text
);

-- =============================================================================
-- SECTION D: DYNAMIC WATER QUALITY STANDARDS (BIS IS 10500:2012 & WHO GDWQ)
-- =============================================================================
create table if not exists public.water_quality_standards (
  id bigint generated always as identity primary key,
  parameter text not null unique,
  label text not null,
  unit text not null,
  acceptable_min double precision,
  acceptable_max double precision,
  permissible_min double precision,
  permissible_max double precision,
  caution_low double precision,
  caution_high double precision,
  acceptable_range_text text not null,
  source_citation text not null,
  is_active boolean not null default true,
  updated_at timestamptz not null default now()
);

-- =============================================================================
-- SECTION E: WATER SAMPLES, ML MODELS & PREDICTIONS
-- =============================================================================
create table if not exists public.water_samples (
  id bigint generated always as identity primary key,
  sample_code text not null unique
    default ('AQ-2026-' || lpad(nextval('public.water_sample_code_seq')::text, 4, '0')),
  location_id bigint references public.sample_locations(id) on delete set null,
  device_id bigint references public.sensor_devices(id) on delete set null,
  submitted_by uuid references public.user_profiles(id) on delete set null,
  location_label text not null,
  latitude double precision check (latitude is null or (latitude between -90.0 and 90.0)),
  longitude double precision check (longitude is null or (longitude between -180.0 and 180.0)),
  sample_point extensions.geography(Point, 4326),
  is_pune_bbox_verified boolean not null default false,
  water_source text not null
    check (water_source in ('Tap', 'Borewell', 'Well', 'River', 'Other')),
  water_treatment text
    check (water_treatment is null or water_treatment in ('Untreated', 'Filtered', 'Chlorinated', 'Boiled', 'RO', 'Other')),
  ph double precision not null check (ph between 0.0 and 14.0),
  tds_mg_l double precision not null check (tds_mg_l between 0.0 and 50000.0),
  turbidity_ntu double precision not null check (turbidity_ntu between 0.0 and 1000.0),
  temperature_c double precision not null check (temperature_c between 0.0 and 70.0),
  dissolved_oxygen_mg_l double precision check (dissolved_oxygen_mg_l is null or (dissolved_oxygen_mg_l between 0.0 and 25.0)),
  data_origin text not null default 'USER_MANUAL'
    check (data_origin in ('USER_MANUAL', 'DEMO_PUNE', 'ESP32_IOT', 'LAB_VERIFIED')),
  collected_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create table if not exists public.model_metadata (
  id bigint generated always as identity primary key,
  model_name text not null,
  model_version text not null default '1.0.0',
  task_description text not null,
  dataset_name text not null,
  dataset_total_rows integer not null,
  sampled_rows_used integer not null,
  train_size integer not null,
  test_size integer not null,
  features jsonb not null,
  metrics jsonb not null,
  confusion_matrix jsonb not null,
  feature_importance jsonb not null,
  limitation_notice text not null,
  artifact_path text,
  is_active boolean not null default true,
  trained_at timestamptz not null default now(),
  constraint model_metadata_name_version_uniq unique (model_name, model_version)
);

create table if not exists public.prediction_results (
  id bigint generated always as identity primary key,
  sample_id bigint not null unique references public.water_samples(id) on delete cascade,
  model_id bigint references public.model_metadata(id) on delete set null,
  assessment_status text not null
    check (assessment_status in ('Safe', 'Moderate Risk', 'High Risk', 'Assessment Unavailable')),
  assessment_basis text not null default 'BIS_WHO_STANDARDS',
  ml_benchmark_band text,
  ml_benchmark_confidence double precision,
  ml_potability_status text not null default 'Assessment Unavailable',
  parameter_checks jsonb not null,
  shap_values jsonb,
  explanation_text text not null,
  is_certified_test boolean not null default false,
  predicted_at timestamptz not null default now()
);

-- =============================================================================
-- SECTION F: ALERTS & SYSTEM AUDIT TRAIL
-- =============================================================================
create table if not exists public.alerts (
  id bigint generated always as identity primary key,
  sample_id bigint not null references public.water_samples(id) on delete cascade,
  location_id bigint references public.sample_locations(id) on delete set null,
  location_label text not null,
  alert_type text not null,
  parameter text not null,
  observed_value double precision not null,
  unit text not null,
  reference_threshold text not null,
  severity text not null check (severity in ('Critical', 'Warning', 'Info')),
  message text not null,
  is_acknowledged boolean not null default false,
  acknowledged_by uuid references public.user_profiles(id) on delete set null,
  acknowledged_at timestamptz,
  resolution_notes text,
  created_at timestamptz not null default now()
);

create table if not exists public.audit_logs (
  id bigint generated always as identity primary key,
  actor_id uuid references public.user_profiles(id) on delete set null,
  actor_label text not null default 'system',
  action text not null,
  entity_type text not null,
  entity_id text,
  details jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

-- =============================================================================
-- SECTION G: WEATHER & ENVIRONMENTAL OBSERVATIONS (Phase 2 Disease-Risk Hook)
-- =============================================================================
create table if not exists public.weather_observations (
  id bigint generated always as identity primary key,
  location_id bigint references public.sample_locations(id) on delete cascade,
  observed_date date not null,
  avg_temperature_c double precision,
  rainfall_mm double precision check (rainfall_mm is null or rainfall_mm >= 0.0),
  humidity_pct double precision check (humidity_pct is null or (humidity_pct between 0.0 and 100.0)),
  flooding_flag boolean not null default false,
  source text not null default 'Manual / IMD Reference',
  created_at timestamptz not null default now(),
  constraint weather_loc_date_uniq unique (location_id, observed_date)
);

-- =============================================================================
-- TRIGGERS: Auto-populate PostGIS Geography Points & Pune Bounding-Box Verification
-- =============================================================================
create or replace function public.sync_location_geo()
returns trigger
language plpgsql
set search_path = public, extensions
as $$
begin
  if new.latitude is not null and new.longitude is not null then
    new.location_point := extensions.ST_SetSRID(extensions.ST_MakePoint(new.longitude, new.latitude), 4326)::extensions.geography;
    new.is_verified_geo := (new.latitude between 18.0 and 19.5 and new.longitude between 73.3 and 75.2);
  else
    new.location_point := null;
    new.is_verified_geo := false;
  end if;
  return new;
end;
$$;

drop trigger if exists trg_sample_locations_geo on public.sample_locations;
create trigger trg_sample_locations_geo
  before insert or update of latitude, longitude on public.sample_locations
  for each row execute function public.sync_location_geo();

create or replace function public.sync_sample_geo()
returns trigger
language plpgsql
set search_path = public, extensions
as $$
begin
  if new.latitude is not null and new.longitude is not null then
    new.sample_point := extensions.ST_SetSRID(extensions.ST_MakePoint(new.longitude, new.latitude), 4326)::extensions.geography;
    new.is_pune_bbox_verified := (new.latitude between 18.0 and 19.5 and new.longitude between 73.3 and 75.2);
  else
    new.sample_point := null;
    new.is_pune_bbox_verified := false;
  end if;
  return new;
end;
$$;

drop trigger if exists trg_water_samples_geo on public.water_samples;
create trigger trg_water_samples_geo
  before insert or update of latitude, longitude on public.water_samples
  for each row execute function public.sync_sample_geo();

-- =============================================================================
-- INDEXES (Foreign Keys, Geospatial GIST, Time-Series, JSONB GIN, Trigram Search)
-- =============================================================================
create index if not exists idx_locations_created_by on public.sample_locations (created_by);
create index if not exists idx_locations_geog on public.sample_locations using gist (location_point);

create index if not exists idx_sensor_devices_loc on public.sensor_devices (location_id);
create index if not exists idx_sensor_calibrations_dev on public.sensor_calibrations (device_id, calibrated_at desc);

create index if not exists idx_samples_location_id on public.water_samples (location_id);
create index if not exists idx_samples_device_id on public.water_samples (device_id);
create index if not exists idx_samples_submitted_by on public.water_samples (submitted_by);
create index if not exists idx_samples_origin_collected on public.water_samples (data_origin, collected_at desc);
create index if not exists idx_samples_source on public.water_samples (water_source);
create index if not exists idx_samples_geog on public.water_samples using gist (sample_point);
create index if not exists idx_samples_loc_trgm on public.water_samples using gin (location_label extensions.gin_trgm_ops);

create index if not exists idx_predictions_sample_id on public.prediction_results (sample_id);
create index if not exists idx_predictions_model_id on public.prediction_results (model_id);
create index if not exists idx_predictions_status on public.prediction_results (assessment_status);
create index if not exists idx_predictions_checks_gin on public.prediction_results using gin (parameter_checks jsonb_path_ops);

create index if not exists idx_alerts_sample_id on public.alerts (sample_id);
create index if not exists idx_alerts_location_id on public.alerts (location_id);
create index if not exists idx_alerts_ack_sev_created on public.alerts (is_acknowledged, severity, created_at desc);
create index if not exists idx_alerts_acknowledged_by on public.alerts (acknowledged_by);

create index if not exists idx_audit_logs_actor on public.audit_logs (actor_id, created_at desc);
create index if not exists idx_weather_loc_date on public.weather_observations (location_id, observed_date desc);

-- =============================================================================
-- VIEWS (SECURITY INVOKER — Respects RLS, eliminates N+1 Location queries)
-- =============================================================================
create or replace view public.v_location_summary
with (security_invoker = true) as
select
  l.id,
  l.region,
  l.locality_name,
  l.ward_code,
  l.latitude,
  l.longitude,
  l.is_pune_pilot,
  l.is_verified_geo,
  l.location_origin,
  count(s.id)::int as sample_count,
  round(avg(s.ph)::numeric, 2)::double precision as avg_ph,
  round(avg(s.tds_mg_l)::numeric, 1)::double precision as avg_tds_mg_l,
  round(avg(s.turbidity_ntu)::numeric, 2)::double precision as avg_turbidity_ntu,
  max(s.collected_at) as latest_sample_at,
  (
    select pr.assessment_status
    from public.water_samples ws
    join public.prediction_results pr on pr.sample_id = ws.id
    where ws.location_id = l.id
    order by ws.collected_at desc, ws.id desc
    limit 1
  ) as latest_status
from public.sample_locations l
left join public.water_samples s on s.location_id = l.id
group by l.id;

create or replace view public.v_samples_enriched
with (security_invoker = true) as
select
  s.id,
  s.sample_code,
  s.location_id,
  s.location_label,
  s.latitude,
  s.longitude,
  s.is_pune_bbox_verified,
  s.water_source,
  s.water_treatment,
  s.ph,
  s.tds_mg_l,
  s.turbidity_ntu,
  s.temperature_c,
  s.dissolved_oxygen_mg_l,
  s.data_origin,
  s.collected_at,
  p.assessment_status,
  p.assessment_basis,
  p.ml_potability_status,
  p.ml_benchmark_band,
  p.ml_benchmark_confidence,
  p.is_certified_test,
  p.predicted_at
from public.water_samples s
left join public.prediction_results p on p.sample_id = s.id;

-- =============================================================================
-- ROW LEVEL SECURITY (RLS) & DATA API PERMISSIONS
-- =============================================================================
alter table public.user_profiles enable row level security;
alter table public.sample_locations enable row level security;
alter table public.sensor_devices enable row level security;
alter table public.sensor_calibrations enable row level security;
alter table public.water_quality_standards enable row level security;
alter table public.water_samples enable row level security;
alter table public.model_metadata enable row level security;
alter table public.prediction_results enable row level security;
alter table public.alerts enable row level security;
alter table public.audit_logs enable row level security;
alter table public.weather_observations enable row level security;

-- Public read access for monitoring & reference tables (Data API safe)
drop policy if exists "read_locations" on public.sample_locations;
create policy "read_locations" on public.sample_locations
  for select to anon, authenticated using (true);

drop policy if exists "insert_locations_auth" on public.sample_locations;
create policy "insert_locations_auth" on public.sample_locations
  for insert to authenticated
  with check ((select private.current_user_role()) in ('admin', 'analyst'));

drop policy if exists "read_standards" on public.water_quality_standards;
create policy "read_standards" on public.water_quality_standards
  for select to anon, authenticated using (is_active = true);

drop policy if exists "read_devices" on public.sensor_devices;
create policy "read_devices" on public.sensor_devices
  for select to anon, authenticated using (true);

drop policy if exists "read_calibrations_auth" on public.sensor_calibrations;
create policy "read_calibrations_auth" on public.sensor_calibrations
  for select to authenticated using (true);

drop policy if exists "read_samples" on public.water_samples;
create policy "read_samples" on public.water_samples
  for select to anon, authenticated using (true);

drop policy if exists "insert_samples_auth" on public.water_samples;
create policy "insert_samples_auth" on public.water_samples
  for insert to authenticated
  with check ((select auth.uid()) = submitted_by or (select private.current_user_role()) in ('admin', 'analyst'));

drop policy if exists "read_predictions" on public.prediction_results;
create policy "read_predictions" on public.prediction_results
  for select to anon, authenticated using (true);

drop policy if exists "read_alerts" on public.alerts;
create policy "read_alerts" on public.alerts
  for select to anon, authenticated using (true);

drop policy if exists "ack_alerts_auth" on public.alerts;
create policy "ack_alerts_auth" on public.alerts
  for update to authenticated
  using ((select private.current_user_role()) in ('admin', 'analyst'))
  with check ((select private.current_user_role()) in ('admin', 'analyst'));

drop policy if exists "read_model_metadata" on public.model_metadata;
create policy "read_model_metadata" on public.model_metadata
  for select to anon, authenticated using (true);

drop policy if exists "read_weather" on public.weather_observations;
create policy "read_weather" on public.weather_observations
  for select to anon, authenticated using (true);

drop policy if exists "own_profile_select" on public.user_profiles;
create policy "own_profile_select" on public.user_profiles
  for select to authenticated
  using ((select auth.uid()) = id or (select private.current_user_role()) = 'admin');

drop policy if exists "own_profile_update" on public.user_profiles;
create policy "own_profile_update" on public.user_profiles
  for update to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

drop policy if exists "audit_logs_admin_select" on public.audit_logs;
create policy "audit_logs_admin_select" on public.audit_logs
  for select to authenticated
  using ((select private.current_user_role()) = 'admin');

-- Explicit grants for Supabase Data API roles (Principle #4)
grant usage on schema public to anon, authenticated, service_role;
grant select on public.sample_locations, public.water_quality_standards, public.sensor_devices,
  public.water_samples, public.prediction_results, public.alerts, public.model_metadata,
  public.weather_observations, public.v_location_summary, public.v_samples_enriched
  to anon, authenticated;
grant select, update on public.user_profiles to authenticated;
grant select on public.sensor_calibrations, public.audit_logs to authenticated;
grant insert on public.sample_locations, public.water_samples to authenticated;
grant update on public.alerts to authenticated;
