// Client for the original MediLens AI FastAPI backend (backend/main.py).
// /api is proxied to http://127.0.0.1:8000 by Vite. Responses are reshaped
// here into the small set of fields the pages use.
import { FEATURE_META, GROUP_LABEL, modelName } from './content';

const T = { A: 'track_a', B: 'track_b' };
const cache = new Map();

async function call(path, body) {
  const res = await fetch(`/api${path}`, body
    ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
    : undefined);
  let data = null;
  try {
    data = await res.json();
  } catch {
    // no JSON body
  }
  if (!res.ok) {
    const d = data?.detail;
    const problems = Array.isArray(d)
      ? d.map((x) => (typeof x === 'string' ? x : `${FEATURE_META[(x.loc || []).at(-1)]?.label ?? (x.loc || []).at(-1) ?? ''}: ${x.msg}`))
      : [typeof d === 'string' ? d : `The server replied ${res.status}.`];
    const err = new Error(problems.join(' '));
    err.problems = problems;
    throw err;
  }
  return data;
}

function get(path, shape = (x) => x) {
  if (!cache.has(path)) {
    const p = call(path).then(shape).catch((e) => {
      cache.delete(path);
      throw e;
    });
    cache.set(path, p);
  }
  return cache.get(path);
}

function feature(f) {
  const meta = FEATURE_META[f.name] || {};
  const kind = f.type === 'binary' ? 'bin' : f.type === 'categorical_test' ? 'test' : f.name.endsWith('_score_0_10') ? 'score' : 'num';
  return {
    key: f.name,
    label: meta.label || f.name,
    unit: meta.unit ?? f.unit,
    step: meta.step ?? 1,
    group: GROUP_LABEL[f.group] || f.group,
    kind,
    min: f.min,
    max: f.max,
    desc: (f.description || '').replace(/^Simulated\s+/i, '').replace(/^./, (c) => c.toUpperCase()),
  };
}

function models(d) {
  return {
    track: d.track,
    features: d.features,
    n_test: d.test_sample_count,
    selected: d.selected_model_id,
    classes: d.models[0].classes,
    models: d.models.map((m) => ({
      id: m.model_id,
      name: modelName(m.model_id),
      selected: m.is_selected,
      cv_mean: m.cv_f1_macro_mean,
      cv_sd: m.cv_f1_macro_std,
      test: {
        macro_f1: m.macro_f1,
        weighted_f1: m.weighted_f1,
        accuracy: m.accuracy,
        balanced_accuracy: m.balanced_accuracy,
        roc_auc: m.roc_auc_macro_ovr,
        log_loss: m.log_loss,
      },
      per_class: m.per_class_metrics,
      confusion: m.confusion_matrix,
      seconds: m.training_time_sec,
      latency_ms: m.inference_latency_ms,
    })),
  };
}

export const api = {
  health: () => call('/health'),
  overview: () => get('/overview'),
  quality: () => get('/dataset-quality'),
  distribution: () => get('/class-distribution'),
  comparison: () => get('/experiment-comparison'),
  features: (t) => get(`/features?track=${T[t]}`, (list) => list.map(feature)),
  models: (t) => get(`/models?track=${T[t]}`, models),
  importance: (t) => get(`/feature-importance?track=${T[t]}`),
  errors: (t) => get(`/error-analysis?track=${T[t]}`),
  predict: (t, values, modelId) =>
    call('/predict', { track: T[t], ...(modelId ? { model_id: modelId } : {}), ...values }).then((r) => ({
      predicted: r.predicted_pattern,
      confidence: r.confidence,
      probabilities: Object.fromEntries(Object.entries(r.probability_distribution).sort((a, b) => b[1] - a[1])),
      model: r.model_id,
      track: t,
      featureCount: r.feature_count,
    })),
};
