import React, { useEffect, useState } from 'react';
import { AlertCircle, BarChart3, ShieldAlert } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import type { ModelPerformanceResponse } from '../types/api';

export const ModelPerformance: React.FC = () => {
  const [payload, setPayload] = useState<ModelPerformanceResponse | null>(null);
  const [activeModel, setActiveModel] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getModelPerformance()
      .then((res) => {
        setPayload(res);
        if (res.model_report?.selected_model) {
          setActiveModel(res.model_report.selected_model);
        }
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
        Failed to load ML performance report: {error}
      </div>
    );
  }

  if (!payload) {
    return <div className="p-8 text-sm text-slate-500">Loading ML evaluation artifacts...</div>;
  }

  const report = payload.model_report;
  const audit = payload.dataset_audit;

  if (!report) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
        ML benchmark report not found. Run <code>ml/training/train_benchmark.py</code> to generate metrics.
      </div>
    );
  }

  const modelNames = Object.keys(report.models);
  const current = report.models[activeModel] ?? report.models[modelNames[0]];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Machine Learning Model Performance</h2>
          <p className="text-sm text-slate-600">
            Metrics loaded dynamically from <code>{report.saved_model_path}</code> &{' '}
            <code>model_report.json</code>.
          </p>
        </div>

        <div className="flex gap-1 rounded-lg border border-slate-200 bg-white p-1">
          {modelNames.map((name) => (
            <button
              key={name}
              type="button"
              onClick={() => setActiveModel(name)}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold ${
                activeModel === name ? 'bg-navy-900 text-white' : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              {name} {name === report.selected_model ? '(Selected)' : ''}
            </button>
          ))}
        </div>
      </div>

      {/* Honest Scientific Limitation Banner */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
        <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
        <div className="space-y-1">
          <div className="font-bold uppercase tracking-wide text-amber-900">
            Target Verification & Dataset Limitation Notice
          </div>
          <p className="leading-relaxed">{report.scientific_limitation_notice}</p>
        </div>
      </div>

      {/* Dataset & Split Summary */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-medium text-slate-500">Full CSV Dataset Size</div>
          <div className="mt-1 text-2xl font-bold text-navy-900 tabular-nums">
            {report.dataset_total_rows.toLocaleString()}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {audit ? `${audit.total_columns} cols · ${audit.missing_values_total} missing` : report.dataset_name}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-medium text-slate-500">Stratified Benchmark Sample</div>
          <div className="mt-1 text-2xl font-bold text-navy-900 tabular-nums">
            {report.sampled_rows_used.toLocaleString()}
          </div>
          <div className="mt-1 text-xs text-slate-500 tabular-nums">
            Train: {report.train_size.toLocaleString()} / Test: {report.test_size.toLocaleString()} (80/20)
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-medium text-slate-500">Selected Benchmark Algorithm</div>
          <div className="mt-1 text-2xl font-bold text-teal-700">{report.selected_model}</div>
          <div className="mt-1 text-xs text-slate-500">5-Fold Stratified CV + Leakage Prevention</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-medium text-slate-500">Pune Coordinate Audit</div>
          <div className="mt-1 text-2xl font-bold text-navy-900 tabular-nums">
            {audit
              ? `${audit.pune_coordinate_audit.rows_within_pune_bbox_18_to_19_5N_73_3_to_75_2E} / ${audit.pune_coordinate_audit.rows_labelled_pune}`
              : '—'}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {audit ? `${audit.pune_coordinate_audit.pct_within_pune_bbox}% in Pune bbox` : 'Audit unavailable'}
          </div>
        </div>
      </div>

      {/* Test Evaluation Metrics */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-teal-600" />
            <h3 className="text-sm font-semibold text-navy-900">
              Held-Out Test Set & 5-Fold CV Metrics — {activeModel}
            </h3>
          </div>
          <span className="text-xs text-slate-500">Target: {report.target_definition.positive_class_1}</span>
        </div>

        <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
          {[
            ['Accuracy', current.test_metrics.accuracy, current.cv_5fold.accuracy_mean],
            ['Precision', current.test_metrics.precision, current.cv_5fold.precision_mean],
            ['Recall', current.test_metrics.recall, current.cv_5fold.recall_mean],
            ['F1-Score', current.test_metrics.f1_score, current.cv_5fold.f1_mean],
            ['ROC-AUC', current.test_metrics.roc_auc ?? 0, null],
          ].map(([label, testVal, cvVal]) => (
            <div key={String(label)} className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <div className="text-xs font-medium text-slate-500">{label}</div>
              <div className="mt-1 text-2xl font-bold text-navy-900 tabular-nums">
                {(Number(testVal) * 100).toFixed(2)}%
              </div>
              {cvVal !== null && (
                <div className="mt-1 text-[11px] text-slate-500 tabular-nums">
                  5-Fold CV: {(Number(cvVal) * 100).toFixed(2)}%
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Confusion Matrix + Feature Importance */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-5">
          <h3 className="text-sm font-semibold text-navy-900">Confusion Matrix (Test Set, n={report.test_size.toLocaleString()})</h3>
          <p className="mb-4 text-xs text-slate-500">
            Actual vs. Predicted Synthetic WQI Risk Band
          </p>

          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            <div />
            <div className="font-semibold text-slate-600">Pred: Elevated (0)</div>
            <div className="font-semibold text-slate-600">Pred: Lower-Risk (1)</div>

            <div className="flex items-center justify-end pr-2 font-semibold text-slate-600">
              Actual: Elevated (0)
            </div>
            <div className="rounded-lg border border-teal-200 bg-teal-50 p-4">
              <div className="text-xl font-bold text-teal-900 tabular-nums">
                {current.confusion_matrix.tn.toLocaleString()}
              </div>
              <div className="text-[11px] text-teal-700">True Negative</div>
            </div>
            <div className="rounded-lg border border-rose-200 bg-rose-50 p-4">
              <div className="text-xl font-bold text-rose-900 tabular-nums">
                {current.confusion_matrix.fp.toLocaleString()}
              </div>
              <div className="text-[11px] text-rose-700">False Positive</div>
            </div>

            <div className="flex items-center justify-end pr-2 font-semibold text-slate-600">
              Actual: Lower-Risk (1)
            </div>
            <div className="rounded-lg border border-rose-200 bg-rose-50 p-4">
              <div className="text-xl font-bold text-rose-900 tabular-nums">
                {current.confusion_matrix.fn.toLocaleString()}
              </div>
              <div className="text-[11px] text-rose-700">False Negative</div>
            </div>
            <div className="rounded-lg border border-teal-200 bg-teal-50 p-4">
              <div className="text-xl font-bold text-teal-900 tabular-nums">
                {current.confusion_matrix.tp.toLocaleString()}
              </div>
              <div className="text-[11px] text-teal-700">True Positive</div>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-7">
          <h3 className="text-sm font-semibold text-navy-900">
            Permutation Feature Importance (Held-Out F1 Drop)
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Phase-1 predictors only (lab-only and clinical columns excluded to prevent leakage)
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={current.permutation_importance} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={130} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="importance_mean" name="Mean F1 Importance" fill="#0f2942" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Leakage Prevention Details */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 text-sm font-semibold text-navy-900">
          <AlertCircle className="h-4 w-4 text-teal-600" /> Leakage Prevention & Feature Scope
        </div>
        <div className="mt-3 grid grid-cols-1 gap-4 text-xs md:grid-cols-2">
          <div>
            <div className="font-semibold text-slate-700">Included Phase-1 Features:</div>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {report.features_used.map((f) => (
                <span key={f} className="rounded bg-teal-50 px-2 py-1 font-mono text-teal-800">
                  {f}
                </span>
              ))}
            </div>
          </div>
          <div>
            <div className="font-semibold text-slate-700">Excluded (Lab-Only / Target-Leaking):</div>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {report.excluded_features_leakage_prevention.map((f) => (
                <span key={f} className="rounded bg-slate-100 px-2 py-1 font-mono text-slate-700">
                  {f}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
