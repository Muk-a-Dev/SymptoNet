// All requests go to /api, which Vite proxies to the FastAPI server on :8100.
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
    const detail = data?.detail;
    const err = new Error(Array.isArray(detail) ? detail.join(' ') : detail || `The server replied ${res.status}.`);
    err.problems = Array.isArray(detail) ? detail.map((d) => (typeof d === 'string' ? d : d.msg)) : [err.message];
    throw err;
  }
  return data;
}

// GET requests are cached for the session; results never change while the app runs.
function get(path) {
  if (!cache.has(path)) {
    const p = call(path).catch((e) => {
      cache.delete(path);
      throw e;
    });
    cache.set(path, p);
  }
  return cache.get(path);
}

export const api = {
  health: () => call('/health'),
  schema: () => get('/schema'),
  summary: () => get('/summary'),
  classes: () => get('/classes'),
  audit: () => get('/audit'),
  models: (t) => get(`/models/${t}`),
  importance: (t) => get(`/importance/${t}`),
  errors: (t, model) => get(`/errors/${t}?model=${model}`),
  predict: (body) => call('/predict', body),
  sweep: (body) => call('/sweep', body),
};
