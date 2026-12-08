export type WaterSource = 'Tap' | 'Borewell' | 'Well' | 'River' | 'Other';
export type AssessmentStatus = 'Safe' | 'Moderate Risk' | 'High Risk' | 'Assessment Unavailable';
export type DataOrigin = 'USER_MANUAL' | 'DEMO_PUNE';

export interface ParameterCheck {
  parameter: string;
  label: string;
  observed_value: number;
  unit: string;
  reference_range: string;
  source: string;
  status: 'Normal' | 'Caution' | 'Abnormal';
  explanation: string;
}

export interface PredictionDetail {
  assessment_status: AssessmentStatus;
  assessment_basis: string;
  ml_potability_status: string;
  ml_benchmark_band: string | null;
  ml_benchmark_confidence: number | null;
  explanation_text: string;
  parameter_checks: ParameterCheck[];
  is_certified_test: boolean;
  disclaimer: string;
  predicted_at: string;
}

export interface SampleRecord {
  id: number;
  sample_code: string;
  location_id: number | null;
  location_label: string;
  latitude: number | null;
  longitude: number | null;
  water_source: string;
  ph: number;
  tds_mg_l: number;
  turbidity_ntu: number;
  temperature_c: number;
  data_origin: DataOrigin | string;
  collected_at: string;
  prediction: PredictionDetail | null;
}

export interface SampleAssessRequest {
  ph: number;
  tds_mg_l: number;
  turbidity_ntu: number;
  temperature_c: number;
  water_source: WaterSource;
  location_id?: number | null;
  region: string;
  locality_name: string;
  latitude?: number | null;
  longitude?: number | null;
  save_to_db: boolean;
}

export interface SampleAssessResponse {
  saved: boolean;
  sample: SampleRecord | null;
  prediction: PredictionDetail;
  alerts_triggered: number;
}

export interface SampleListResponse {
  total: number;
  page: number;
  page_size: number;
  items: SampleRecord[];
}

export interface LocationItem {
  id: number;
  region: string;
  locality_name: string;
  latitude: number | null;
  longitude: number | null;
  is_pune_pilot: boolean;
  location_origin: string;
  sample_count: number;
  latest_status: AssessmentStatus | null;
  latest_sample_at: string | null;
}

export interface LocationTrendPoint {
  sample_code: string;
  collected_at: string;
  ph: number;
  tds_mg_l: number;
  turbidity_ntu: number;
  temperature_c: number;
  assessment_status: AssessmentStatus;
  data_origin: string;
}

export interface LocationTrendsResponse {
  location: LocationItem;
  sufficient_for_trend: boolean;
  points: LocationTrendPoint[];
}

export interface AlertItem {
  id: number;
  sample_id: number;
  sample_code: string | null;
  location_id: number | null;
  location_label: string;
  alert_type: string;
  parameter: string;
  observed_value: number;
  unit: string;
  reference_threshold: string;
  severity: 'Critical' | 'Warning' | 'Info' | string;
  message: string;
  is_acknowledged: boolean;
  created_at: string;
}

export interface DashboardOverview {
  total_samples: number;
  manual_samples: number;
  demo_samples: number;
  status_counts: Record<string, number>;
  latest_assessment: {
    sample_code: string;
    location_label: string;
    water_source: string;
    assessment_status: AssessmentStatus;
    predicted_at: string;
    data_origin: string;
  } | null;
  averages: {
    ph: number | null;
    tds_mg_l: number | null;
    turbidity_ntu: number | null;
  };
  recent_alerts: AlertItem[];
  location_distribution: { locality: string; count: number }[];
  trend_series: {
    sample_code: string;
    timestamp: string;
    label: string;
    location: string;
    ph: number;
    tds_mg_l: number;
    turbidity_ntu: number;
    temperature_c: number;
    status: AssessmentStatus;
    data_origin: string;
  }[];
  origin_filter: string;
}

export interface SensorStatusResponse {
  hardware_platform: string;
  connection_status: string;
  phase_note: string;
  parameters: {
    parameter: string;
    label: string;
    unit: string;
    planned_sensor: string;
    operating_range: string;
    reference_limit: string;
    current_mode: string;
    connection_status: string;
  }[];
}

export interface ModelMetricsEntry {
  cv_5fold: {
    accuracy_mean: number;
    accuracy_std: number;
    precision_mean: number;
    recall_mean: number;
    f1_mean: number;
  };
  test_metrics: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    roc_auc: number | null;
  };
  confusion_matrix: {
    labels: string[];
    matrix: number[][];
    tn: number;
    fp: number;
    fn: number;
    tp: number;
  };
  permutation_importance: {
    feature: string;
    importance_mean: number;
    importance_std: number;
  }[];
  model_feature_importance: {
    feature: string;
    importance: number;
  }[];
}

export interface ModelPerformanceResponse {
  model_available: boolean;
  model_report: {
    generated_at: string;
    dataset_name: string;
    dataset_total_rows: number;
    sampled_rows_used: number;
    train_size: number;
    test_size: number;
    target_definition: {
      positive_class_1: string;
      negative_class_0: string;
      class_balance_in_sample: { class_1_count: number; class_0_count: number };
    };
    features_used: string[];
    excluded_features_leakage_prevention: string[];
    selected_model: string;
    models: Record<string, ModelMetricsEntry>;
    scientific_limitation_notice: string;
    saved_model_path: string;
  } | null;
  dataset_audit: {
    total_rows: number;
    total_columns: number;
    missing_values_total: number;
    exact_duplicate_rows: number;
    pune_coordinate_audit: {
      rows_labelled_pune: number;
      rows_within_pune_bbox_18_to_19_5N_73_3_to_75_2E: number;
      pct_within_pune_bbox: number;
      observed_lat_range: [number, number] | null;
      observed_lon_range: [number, number] | null;
      verdict: string;
    };
    target_verification: {
      wqi_high_band_ge_60_count: number;
      wqi_low_band_le_45_count: number;
      wqi_gap_45_to_60_count: number;
      within_no_disease_wqi_pearson_r: Record<string, number>;
      verdict: string;
    };
  } | null;
}
