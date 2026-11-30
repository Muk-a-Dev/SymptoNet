import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { DX_COLOUR, short } from '../content';

// Load data for a page. `deps` decide when to reload.
export function useData(load, deps) {
  const [state, setState] = useState({ data: null, error: null });
  useEffect(() => {
    let live = true;
    load()
      .then((data) => live && setState({ data, error: null }))
      .catch((error) => live && setState({ data: null, error }));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return state;
}

// Width of an element, for charts that draw to the space they have.
export function useWidth(fallback = 700) {
  const ref = useRef(null);
  const [w, setW] = useState(fallback);
  useLayoutEffect(() => {
    if (!ref.current) return undefined;
    const ro = new ResizeObserver(([e]) => setW(Math.max(260, Math.floor(e.contentRect.width))));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

// Click-to-sort for tables. Returns sorted rows and a header renderer.
export function useSort(rows, initial = null, initialAsc = false) {
  const [sort, setSort] = useState({ key: initial, asc: initialAsc });
  const sorted = sort.key
    ? [...rows].sort((a, b) => {
        const x = sort.get ? sort.get(a) : a[sort.key];
        const y = sort.get ? sort.get(b) : b[sort.key];
        const d = typeof x === 'string' ? x.localeCompare(y) : (x ?? -Infinity) - (y ?? -Infinity);
        return sort.asc ? d : -d;
      })
    : rows;
  const head = (key, label, { get, cls = '', asc = false, extra = null, style } = {}) => (
    <th className={cls} style={style} aria-sort={sort.key === key ? (sort.asc ? 'ascending' : 'descending') : undefined}>
      <button
        type="button"
        className="sort"
        onClick={() => setSort((s) => (s.key === key ? { key, get, asc: !s.asc } : { key, get, asc }))}
      >
        {label}
        {sort.key === key ? (sort.asc ? ' ↑' : ' ↓') : ''}
      </button>
      {extra}
    </th>
  );
  return [sorted, head];
}

export const Loading = ({ what = 'results' }) => <p className="loading">Loading {what}…</p>;

export function Problem({ error }) {
  return (
    <div className="problem" role="alert">
      <strong>Could not load this section.</strong>
      <p>{error?.message || 'Unknown error.'}</p>
      <p className="muted" style={{ fontSize: '0.85rem' }}>
        Is the API running? From the project folder: <code>uvicorn backend.main:app --port 8000</code>
      </p>
    </div>
  );
}

export function Dx({ name, full = true }) {
  return (
    <span className="dx" style={{ '--c': DX_COLOUR[name] }}>
      {full ? name : short(name)}
    </span>
  );
}

export function Note({ n, children }) {
  return (
    <aside className="note">
      {n && <span className="note-ref">{n}</span>}
      {children}
    </aside>
  );
}

export function Choice({ value, onChange, options, label }) {
  return (
    <span className="choice" role="group" aria-label={label}>
      {options.map(([v, text]) => (
        <button key={v} type="button" aria-pressed={value === v} onClick={() => onChange(v)}>
          {text}
        </button>
      ))}
    </span>
  );
}

export function Bar({ value, max = 1, colour, children }) {
  return (
    <span className="bar-cell" style={{ '--c': colour }}>
      <span>
        <span style={{ width: `${Math.max(0, Math.min(1, value / max)) * 100}%` }} />
      </span>
      <span className="num">{children}</span>
    </span>
  );
}
