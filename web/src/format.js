export const pct = (v, d = 1) => (v == null ? '–' : `${(v * 100).toFixed(d)}%`);
export const dec = (v, d = 3) => (v == null ? '–' : v.toFixed(d));
export const pts = (v, d = 1) => {
  const x = +(v * 100).toFixed(d);
  if (x === 0) return (0).toFixed(d);
  return `${x > 0 ? '+' : '−'}${Math.abs(x).toFixed(d)}`;
};
export const int = (v) => (v == null ? '–' : Math.round(v).toLocaleString('en-GB'));

// Value with sensible precision for its unit.
export function val(v, f) {
  if (v == null || Number.isNaN(v)) return '–';
  if (f?.kind === 'bin') return v ? 'yes' : 'no';
  if (f?.kind === 'test') return v === -1 ? 'not done' : v ? 'positive' : 'negative';
  const step = f?.step ?? 1;
  const d = String(step).includes('.') ? String(step).split('.')[1].length : 0;
  return Number(v).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });
}

export const list = (names) =>
  names.length < 3 ? names.join(' and ') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`;
