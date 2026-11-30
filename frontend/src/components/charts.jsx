// Small SVG charts drawn by hand. Each takes the width it is given and
// keeps its text at a fixed size, so labels stay readable on phones.
import { useState } from 'react';
import { useWidth } from './bits';

const INK = '#1e2230';
const INK3 = '#807a6c';
const RULE = '#d6cdbb';
const RUST = '#b4532a';
const GREEN = '#4e9a2b';

const scale = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);

function ticks(lo, hi, n = 5) {
  const step = (hi - lo) / n;
  const mag = 10 ** Math.floor(Math.log10(step));
  const nice = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((m) => m >= step) || step;
  const out = [];
  for (let v = Math.ceil(lo / nice) * nice; v <= hi + 1e-9; v += nice) out.push(+v.toFixed(10));
  return out;
}

/* Fold plot: one row per model; each CV fold a small dot, the mean a tick,
   the test score a diamond. Shows spread, not just the average. */
export function FoldPlot({ rows, domain, fmt = (v) => v.toFixed(2), onPick, picked }) {
  const [ref, w] = useWidth();
  const labelW = Math.min(170, w * 0.36);
  const rowH = 34;
  const h = rows.length * rowH + 34;
  const x = scale(domain[0], domain[1], labelW + 8, w - 14);
  return (
    <div ref={ref}>
      <svg className="chart" width={w} height={h} role="img" aria-label="Cross-validation folds and test score per model">
        <g className="grid">
          {ticks(domain[0], domain[1]).map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={4} y2={h - 26} />
              <text x={x(t)} y={h - 10} textAnchor="middle" className="axis">
                {fmt(t)}
              </text>
            </g>
          ))}
        </g>
        {rows.map((r, i) => {
          const cy = 4 + i * rowH + rowH / 2;
          const on = picked === r.id;
          return (
            <g key={r.id}>
              {on && <rect x={0} y={cy - rowH / 2} width={w} height={rowH} fill="#f3e2ad" opacity="0.6" />}
              <text x={labelW} y={cy + 4} textAnchor="end" className="label" style={{ fontWeight: r.selected ? 700 : 400 }}>
                {r.label}
              </text>
              <line x1={labelW + 8} x2={w - 14} y1={cy} y2={cy} stroke={RULE} strokeDasharray="1 3" />
              {r.sd != null && (
                <g stroke={INK} strokeWidth={1.2}>
                  <line x1={x(Math.max(domain[0], r.mean - r.sd))} x2={x(Math.min(domain[1], r.mean + r.sd))} y1={cy} y2={cy} />
                  <line x1={x(Math.max(domain[0], r.mean - r.sd))} x2={x(Math.max(domain[0], r.mean - r.sd))} y1={cy - 4} y2={cy + 4} />
                  <line x1={x(Math.min(domain[1], r.mean + r.sd))} x2={x(Math.min(domain[1], r.mean + r.sd))} y1={cy - 4} y2={cy + 4} />
                </g>
              )}
              {(r.folds || []).map((f, j) => (
                <circle key={j} cx={x(f)} cy={cy + ((j % 3) - 1) * 4} r={3} fill="none" stroke={INK3} strokeWidth={1.2}>
                  <title>{`Fold ${j + 1}: ${fmt(f)}`}</title>
                </circle>
              ))}
              <line x1={x(r.mean)} x2={x(r.mean)} y1={cy - 9} y2={cy + 9} stroke={INK} strokeWidth={2.5}>
                <title>{`CV mean ${fmt(r.mean)}${r.sd != null ? ` ± ${fmt(r.sd)}` : ''}`}</title>
              </line>
              {r.test != null && (
                <path d={`M${x(r.test)} ${cy - 6} l6 6 l-6 6 l-6 -6z`} fill={r.selected ? RUST : '#fff'} stroke={RUST} strokeWidth={1.5}>
                  <title>{`Test ${fmt(r.test)}`}</title>
                </path>
              )}
              {onPick && <rect className="hit" x={0} y={cy - rowH / 2} width={w} height={rowH} onClick={() => onPick(r.id)} />}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/* Two-track dot plot: CV mean ± SD for Track A (filled) and B (hollow). */
export function TrackDots({ rows, domain }) {
  const [ref, w] = useWidth();
  const labelW = Math.min(170, w * 0.36);
  const rowH = 30;
  const h = rows.length * rowH + 34;
  const x = scale(domain[0], domain[1], labelW + 8, w - 14);
  return (
    <div ref={ref}>
      <svg className="chart" width={w} height={h} role="img" aria-label="Cross-validated macro-F1 per model for both feature sets">
        <g className="grid">
          {ticks(domain[0], domain[1]).map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={4} y2={h - 26} />
              <text x={x(t)} y={h - 10} textAnchor="middle" className="axis">
                {t.toFixed(1)}
              </text>
            </g>
          ))}
        </g>
        {rows.map((r, i) => {
          const cy = 4 + i * rowH + rowH / 2;
          return (
            <g key={r.label}>
              <text x={labelW} y={cy + 4} textAnchor="end" className="label">
                {r.label}
              </text>
              {r.a && r.b && <line x1={x(r.a.mean)} x2={x(r.b.mean)} y1={cy} y2={cy} stroke={RULE} strokeWidth={4} />}
              {[['a', r.a], ['b', r.b]].map(([k, s]) =>
                s ? (
                  <g key={k}>
                    <line x1={x(s.mean - s.sd)} x2={x(s.mean + s.sd)} y1={cy} y2={cy} stroke={INK} strokeWidth={1.2} />
                    <circle cx={x(s.mean)} cy={cy} r={5} fill={k === 'a' ? INK : '#fbf8f1'} stroke={INK} strokeWidth={1.5}>
                      <title>{`Track ${k.toUpperCase()}: ${s.mean.toFixed(3)} ± ${s.sd.toFixed(3)}`}</title>
                    </circle>
                  </g>
                ) : null,
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/* Horizontal bars with optional SD whiskers. */
export function HBars({ rows, max, fmt = (v) => v.toFixed(3), tickFmt, onPick, mono = false, labelWidth = 190 }) {
  const [ref, w] = useWidth();
  const labelW = Math.min(labelWidth, w * 0.42);
  const rowH = 22;
  const h = rows.length * rowH + 28;
  const top = max ?? Math.max(...rows.map((r) => r.value + (r.sd || 0))) * 1.05;
  const x = scale(0, top, labelW + 8, w - 50);
  return (
    <div ref={ref}>
      <svg className="chart" width={w} height={h} role="img" aria-label="Bar chart">
        <g className="grid">
          {ticks(0, top, 4).map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={0} y2={h - 22} />
              <text x={x(t)} y={h - 8} textAnchor="middle" className="axis">
                {(tickFmt || fmt)(t)}
              </text>
            </g>
          ))}
        </g>
        {rows.map((r, i) => {
          const cy = i * rowH + rowH / 2;
          return (
            <g key={r.key}>
              <text x={labelW} y={cy + 4} textAnchor="end" className="label" style={mono ? { fontFamily: 'Spline Sans Mono, monospace', fontSize: 11 } : undefined}>
                {r.label}
              </text>
              <rect x={x(0)} y={cy - 6} width={Math.max(1, x(Math.max(0, r.value)) - x(0))} height={12} fill={r.colour || INK} />
              {r.sd ? (
                <g stroke={INK3} strokeWidth={1}>
                  <line x1={x(Math.max(0, r.value - r.sd))} x2={x(r.value + r.sd)} y1={cy} y2={cy} />
                  <line x1={x(r.value + r.sd)} x2={x(r.value + r.sd)} y1={cy - 4} y2={cy + 4} />
                </g>
              ) : null}
              <text x={x(Math.max(0, r.value) + (r.sd || 0)) + 6} y={cy + 4} style={{ fontFamily: 'Spline Sans Mono, monospace', fontSize: 10.5 }}>
                {fmt(r.value)}
              </text>
              {onPick && <rect className="hit" x={0} y={cy - rowH / 2} width={w} height={rowH} onClick={() => onPick(r.key)}><title>{`Look up ${r.label}`}</title></rect>}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/* Probability lines across a swept feature. */
export function Lines({ points, series, colours, current, xLabel, fmtX = (v) => v }) {
  const [ref, w] = useWidth();
  const [hidden, setHidden] = useState(() => new Set());
  const [hover, setHover] = useState(null);
  const h = 300;
  const pad = { l: 40, r: 14, t: 12, b: 40 };
  const xs = points.map((p) => p.x);
  const x = scale(Math.min(...xs), Math.max(...xs), pad.l, w - pad.r);
  const y = scale(0, 1, h - pad.b, pad.t);
  const path = (k) => points.map((p, i) => `${i ? 'L' : 'M'}${x(p.x).toFixed(1)} ${y(p[k]).toFixed(1)}`).join('');
  const nearest = (mx) => points.reduce((b, p) => (Math.abs(x(p.x) - mx) < Math.abs(x(b.x) - mx) ? p : b), points[0]);
  const toggle = (k) => setHidden((s) => {
    const n = new Set(s);
    if (n.has(k)) n.delete(k);
    else n.add(k);
    return n;
  });

  return (
    <div ref={ref}>
      <div className="chart-key">
        {series.map((k) => (
          <button key={k} type="button" aria-pressed={!hidden.has(k)} onClick={() => toggle(k)} style={{ '--c': colours[k] }}>
            <i className={k === 'No Target Pattern Detected' ? 'dash' : ''} /> {k}
          </button>
        ))}
      </div>
      <svg
        className="chart" width={w} height={h} role="img" aria-label="Class probabilities across the swept feature"
        onMouseMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          setHover(nearest(e.clientX - r.left));
        }}
        onMouseLeave={() => setHover(null)}
      >
        <g className="grid">
          {[0, 0.25, 0.5, 0.75, 1].map((t) => (
            <g key={t}>
              <line x1={pad.l} x2={w - pad.r} y1={y(t)} y2={y(t)} />
              <text x={pad.l - 6} y={y(t) + 4} textAnchor="end" className="axis">
                {t * 100}%
              </text>
            </g>
          ))}
          {ticks(Math.min(...xs), Math.max(...xs), Math.max(3, Math.floor(w / 110))).map((t) => (
            <text key={t} x={x(t)} y={h - pad.b + 16} textAnchor="middle" className="axis">
              {fmtX(t)}
            </text>
          ))}
        </g>
        <text x={(pad.l + w - pad.r) / 2} y={h - 6} textAnchor="middle" className="label">
          {xLabel}
        </text>
        {current != null && (
          <g>
            <line x1={x(current)} x2={x(current)} y1={pad.t} y2={h - pad.b} stroke={INK} strokeDasharray="3 3" />
            <text x={x(current) + 4} y={pad.t + 10} className="axis">this case</text>
          </g>
        )}
        {series.filter((k) => !hidden.has(k)).map((k) => (
          <path key={k} d={path(k)} fill="none" stroke={colours[k]} strokeWidth={2} strokeDasharray={k === 'No Target Pattern Detected' ? '5 3' : undefined} />
        ))}
        {hover && (
          <g>
            <line x1={x(hover.x)} x2={x(hover.x)} y1={pad.t} y2={h - pad.b} stroke={RULE} />
            {series.filter((k) => !hidden.has(k)).map((k) => (
              <circle key={k} cx={x(hover.x)} cy={y(hover[k])} r={3} fill={colours[k]} />
            ))}
          </g>
        )}
      </svg>
      <p className="readout" aria-live="polite" style={{ minHeight: '1.6em', fontSize: '0.84rem' }}>
        {hover ? (
          <>
            At <b className="num">{fmtX(hover.x)}</b>:{' '}
            {series
              .filter((k) => !hidden.has(k))
              .sort((a, b) => hover[b] - hover[a])
              .slice(0, 3)
              .map((k) => `${k} ${(hover[k] * 100).toFixed(0)}%`)
              .join(' · ')}
          </>
        ) : (
          <span className="muted">Point at the chart to read the values. Click a name in the key to hide or show it.</span>
        )}
      </p>
    </div>
  );
}

/* Reliability diagram: stated confidence against observed accuracy. */
export function Reliability({ bins }) {
  const [ref, w] = useWidth(320);
  const size = Math.min(w, 320);
  const pad = 34;
  const s = scale(0, 1, pad, size - 8);
  const sy = scale(0, 1, size - pad, 8);
  const maxN = Math.max(...bins.map((b) => b.n));
  return (
    <div ref={ref}>
      <svg className="chart" width={size} height={size} style={{ width: size, height: size }} role="img" aria-label="Reliability diagram">
        <g className="grid">
          {[0, 0.5, 1].map((t) => (
            <g key={t}>
              <line x1={s(t)} x2={s(t)} y1={8} y2={size - pad} />
              <line x1={pad} x2={size - 8} y1={sy(t)} y2={sy(t)} />
              <text x={s(t)} y={size - pad + 14} textAnchor="middle" className="axis">{t}</text>
              <text x={pad - 6} y={sy(t) + 4} textAnchor="end" className="axis">{t}</text>
            </g>
          ))}
        </g>
        <line x1={s(0)} y1={sy(0)} x2={s(1)} y2={sy(1)} stroke={INK3} strokeDasharray="4 3" />
        {bins.map((b) => (
          <g key={b.lo}>
            <line x1={s(b.confidence)} x2={s(b.confidence)} y1={sy(b.confidence)} y2={sy(b.accuracy)} stroke={b.accuracy < b.confidence ? RUST : GREEN} strokeWidth={1.5} />
            <circle cx={s(b.confidence)} cy={sy(b.accuracy)} r={2.5 + 5 * Math.sqrt(b.n / maxN)} fill={INK} fillOpacity={0.85}>
              <title>{`Confidence ${(b.confidence * 100).toFixed(0)}%, correct ${(b.accuracy * 100).toFixed(0)}% (${b.n} cases)`}</title>
            </circle>
          </g>
        ))}
        <text x={(pad + size) / 2} y={size - 4} textAnchor="middle" className="label" style={{ fontSize: 11 }}>stated confidence</text>
        <text transform={`translate(10 ${(size - pad) / 2}) rotate(-90)`} textAnchor="middle" className="label" style={{ fontSize: 11 }}>share correct</text>
      </svg>
    </div>
  );
}

/* Stacked horizontal bars (parts of a whole). */
export function StackBars({ rows, parts, colours, fmt = (v) => v }) {
  const [ref, w] = useWidth();
  const labelW = Math.min(150, w * 0.34);
  const rowH = 22;
  const h = rows.length * rowH + 4;
  const total = Math.max(...rows.map((r) => parts.reduce((s, p) => s + (r[p] || 0), 0)));
  const x = scale(0, total, labelW + 8, w - 6);
  return (
    <div ref={ref}>
      <div className="chart-key">
        {parts.map((p) => (
          <span key={p}>
            <i className="dot" style={{ '--c': colours[p], borderColor: colours[p] }} /> {p}
          </span>
        ))}
      </div>
      <svg className="chart" width={w} height={h} role="img" aria-label="Stacked bars">
        {rows.map((r, i) => {
          let acc = 0;
          const cy = i * rowH + rowH / 2;
          return (
            <g key={r.label}>
              <text x={labelW} y={cy + 4} textAnchor="end" className="label">{r.label}</text>
              {parts.map((p) => {
                const x0 = x(acc);
                acc += r[p] || 0;
                return (
                  <rect key={p} x={x0} y={cy - 7} width={Math.max(0, x(acc) - x0 - 1)} height={14} fill={colours[p]}>
                    <title>{`${r.label}, ${p}: ${fmt(r[p] || 0)}`}</title>
                  </rect>
                );
              })}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/* Tiny inline box plot for a table cell: 5th–95th whisker, IQR box, median. */
export function BoxGlyph({ s, lo, hi, width = 120 }) {
  if (s.median == null) return null;
  const pad = 3;
  const x = scale(lo, hi, pad, width - pad);
  return (
    <svg width={width} height={16} aria-label={`median ${s.median}, middle half ${s.q1} to ${s.q3}`} style={{ display: 'block' }}>
      <line x1={pad} x2={width - pad} y1={8} y2={8} stroke={RULE} />
      <line x1={x(s.p05)} x2={x(s.p95)} y1={8} y2={8} stroke={INK3} />
      <rect x={x(s.q1)} y={3} width={Math.max(1.5, x(s.q3) - x(s.q1))} height={10} fill="#ede6d7" stroke={INK} strokeWidth={1} />
      <line x1={x(s.median)} x2={x(s.median)} y1={2} y2={14} stroke={RUST} strokeWidth={2} />
    </svg>
  );
}

/* Signature strip: this diagnosis's middle half against every other one. */
export function RangeRows({ rows, colour }) {
  const [ref, w] = useWidth();
  const labelW = Math.min(170, w * 0.38);
  const rowH = 30;
  const h = rows.length * rowH + 6;
  return (
    <div ref={ref}>
      <svg className="chart" width={w} height={h} role="img" aria-label="Typical range of each finding for this diagnosis compared with the others">
        {rows.map((r, i) => {
          const cy = i * rowH + rowH / 2;
          const x = scale(r.lo, r.hi, labelW + 10, w - 60);
          return (
            <g key={r.key}>
              <text x={labelW} y={cy + 4} textAnchor="end" className="label">{r.label}</text>
              <line x1={labelW + 10} x2={w - 60} y1={cy} y2={cy} stroke={RULE} />
              {r.others.map((o) => (
                <line key={o.name} x1={x(o.v)} x2={x(o.v)} y1={cy - 5} y2={cy + 5} stroke={INK3} strokeWidth={1.2}>
                  <title>{`${o.name}: ${o.label}`}</title>
                </line>
              ))}
              {r.q1 != null && <rect x={x(r.q1)} y={cy - 6} width={Math.max(2, x(r.q3) - x(r.q1))} height={12} fill={colour} fillOpacity={0.25} />}
              <circle cx={x(r.v)} cy={cy} r={5.5} fill={colour} stroke="#fbf8f1" strokeWidth={1.5}>
                <title>{r.valueLabel}</title>
              </circle>
              <text x={w - 54} y={cy + 4} style={{ fontFamily: 'Spline Sans Mono, monospace', fontSize: 10.5 }}>{r.valueLabel}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
