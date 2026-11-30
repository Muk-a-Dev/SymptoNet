import { useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../api';
import { DX_COLOUR, short } from '../content';
import { useData, Loading, Problem, Note, Dx, Bar } from '../components/bits';
import { Lines } from '../components/charts';
import { pct, pts, val } from '../format';
import { PRESETS } from '../data/presets';

const SWEEP_POINTS = 21;

const roundTo = (v, step) => {
  const d = step >= 1 ? 0 : String(step).split('.')[1].length;
  return +(Math.round(v / step) * step).toFixed(d);
};

function localProblems(values, features) {
  const out = [];
  for (const f of features) {
    const v = values[f.key];
    if (v === '' || v == null || Number.isNaN(v)) out.push(`${f.label} is empty.`);
    else if (v < f.min || v > f.max) out.push(`${f.label} must be between ${f.min} and ${f.max}.`);
  }
  if (values.fever_duration_days > values.symptom_duration_days) out.push('Fever duration cannot be longer than symptom duration.');
  return out;
}

function Field({ f, value, onChange }) {
  const id = `in-${f.key}`;
  if (f.kind === 'bin') {
    return (
      <label className="tick">
        <input type="checkbox" checked={value === 1} onChange={(e) => onChange(f.key, e.target.checked ? 1 : 0)} />
        {f.label}
      </label>
    );
  }
  if (f.kind === 'test') {
    return (
      <div className="field">
        <span className="flabel" id={id}>{f.label}</span>
        <span className="tri" role="group" aria-labelledby={id}>
          {[[-1, 'not done'], [0, 'neg'], [1, 'pos']].map(([n, t]) => (
            <button key={n} type="button" className={n === 1 ? 'pos' : ''} aria-pressed={value === n} onClick={() => onChange(f.key, n)}>
              {t}
            </button>
          ))}
        </span>
      </div>
    );
  }
  if (f.kind === 'score') {
    return (
      <div className="field">
        <label htmlFor={id}>
          {f.label} <span className="unit">(0–10)</span>
        </label>
        <span className="score">
          <input id={id} type="range" min={0} max={10} step={1} value={value} onChange={(e) => onChange(f.key, Number(e.target.value))} />
          <output htmlFor={id} className="num">{value}</output>
        </span>
      </div>
    );
  }
  const bad = value === '' || value < f.min || value > f.max;
  return (
    <div className={`field ${bad ? 'bad' : ''}`}>
      <label htmlFor={id}>
        {f.label} {f.unit && <span className="unit">({f.unit})</span>}
      </label>
      <input
        id={id} type="number" inputMode="decimal" min={f.min} max={f.max} step={f.step} value={value}
        onChange={(e) => onChange(f.key, e.target.value === '' ? '' : Number(e.target.value))}
      />
    </div>
  );
}

export default function TryCase({ track, no }) {
  const { data, error } = useData(() => Promise.all([api.features('B'), api.quality(), api.models(track)]), [track]);
  const [values, setValues] = useState(null);
  const [preset, setPreset] = useState('median');
  const [modelId, setModelId] = useState('');
  const [result, setResult] = useState(null);
  const [previous, setPrevious] = useState(null);
  const [problems, setProblems] = useState([]);
  const [busy, setBusy] = useState(false);
  const [sweepKey, setSweepKey] = useState('platelet_count');
  const [sweep, setSweep] = useState(null);
  const [sweepOn, setSweepOn] = useState(false);
  const seq = useRef(0);
  const last = useRef(null);

  const allFeatures = data?.[0];
  const features = useMemo(() => (data ? data[0].filter((f) => data[2].features.includes(f.key)) : []), [data]);

  // Starting cases: the original project's examples, plus one built from the dataset medians.
  const presets = useMemo(() => {
    if (!data) return [];
    const [all, quality] = data;
    const median = Object.fromEntries(
      all.map((f) => {
        const s = quality.feature_summary[f.key];
        if (f.kind === 'test') return [f.key, -1];
        if (f.kind === 'bin') return [f.key, s.mean >= 0.5 ? 1 : 0];
        return [f.key, roundTo(s.median, f.step)];
      }),
    );
    median.fever_duration_days = Math.min(median.fever_duration_days, median.symptom_duration_days);
    return [
      { id: 'median', label: 'An ambiguous case (dataset medians)', values: median },
      ...Object.entries(PRESETS).map(([id, p]) => ({ id, label: `Example: ${p.label}`, values: p.data })),
    ];
  }, [data]);

  const current = values || presets.find((p) => p.id === preset)?.values;
  const model = modelId || data?.[2].selected;

  useEffect(() => {
    if (!current || !model) return undefined;
    const local = localProblems(current, features);
    if (local.length) {
      setProblems(local);
      return undefined;
    }
    const id = ++seq.current;
    const t = setTimeout(async () => {
      setBusy(true);
      try {
        const res = await api.predict(track, current, model);
        if (id !== seq.current) return;
        const same = last.current && last.current.model === res.model && last.current.track === res.track
          && JSON.stringify(last.current.probabilities) === JSON.stringify(res.probabilities);
        if (!same) {
          setPrevious(last.current && last.current.track === res.track && last.current.model === res.model ? last.current : null);
          last.current = res;
        }
        setResult(res);
        setProblems([]);
        if (sweepOn) {
          const f = allFeatures.find((x) => x.key === sweepKey);
          let lo = f.min;
          let hi = f.max;
          if (f.key === 'fever_duration_days') hi = Math.min(hi, current.symptom_duration_days);
          if (f.key === 'symptom_duration_days') lo = Math.max(lo, current.fever_duration_days);
          const xs = [...new Set(Array.from({ length: SWEEP_POINTS }, (_, i) => roundTo(lo + ((hi - lo) * i) / (SWEEP_POINTS - 1), f.step)))];
          const outs = await Promise.all(xs.map((x) => api.predict(track, { ...current, [f.key]: x }, model)));
          if (id === seq.current) {
            setSweep({ key: f.key, track, range: [lo, hi], model: res.model, points: xs.map((x, i) => ({ x, ...outs[i].probabilities })) });
          }
        }
      } catch (e) {
        if (id === seq.current) setProblems(e.problems || [e.message]);
      } finally {
        if (id === seq.current) setBusy(false);
      }
    }, 300);
    return () => clearTimeout(t);
  }, [current, model, track, features, allFeatures, sweepOn, sweepKey]);

  if (error) return <Problem error={error} />;
  if (!data || !current) return <Loading what="the form" />;
  const models = data[2];

  const change = (key, v) => setValues({ ...current, [key]: v });
  const groups = [...new Set(features.map((f) => f.group))];
  const sweepable = features.filter((f) => f.kind === 'num' || f.kind === 'score');
  const sweepF = allFeatures.find((f) => f.key === sweepKey);
  const ranked = result ? Object.entries(result.probabilities) : [];

  return (
    <>
      <p className="sec-no">§{no} Try a case</p>
      <h1>Enter a case and watch the probabilities move</h1>
      <p className="standfirst">
        Change any finding and the model reruns as you edit. The first starting case takes the median of every
        finding in the dataset, so it sits between classes; the others are the project's example records, which the
        models find easy.
      </p>

      <div className="controls wide">
        <label htmlFor="preset">Start from</label>
        <select id="preset" value={values ? '' : preset} onChange={(e) => { setPreset(e.target.value); setValues(null); }}>
          {values && <option value="">(edited)</option>}
          {presets.map((p) => (
            <option key={p.id} value={p.id}>{p.label}</option>
          ))}
        </select>
        <label htmlFor="cmodel">Model</label>
        <select id="cmodel" value={model} onChange={(e) => setModelId(e.target.value)}>
          {models.models.filter((m) => m.id !== 'dummy').map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
              {m.selected ? ' (selected)' : ''}
            </option>
          ))}
        </select>
      </div>

      <div className="case-layout">
        <form className="case-form" onSubmit={(e) => e.preventDefault()}>
          {groups.map((g) => (
            <fieldset key={g}>
              <legend>{g}</legend>
              <div className="fields">
                {features.filter((f) => f.group === g).map((f) => (
                  <Field key={f.key} f={f} value={current[f.key]} onChange={change} />
                ))}
              </div>
            </fieldset>
          ))}
          {track === 'A' && (
            <p className="muted" style={{ fontSize: '0.86rem' }}>
              Diagnostic test results are not used on Track A. Switch to Track B in the side panel to enter them.
            </p>
          )}
        </form>

        <aside className="verdict" aria-live="polite">
          <p className="kicker">{busy ? 'Updating…' : 'Most likely'}</p>
          {problems.length > 0 && (
            <div className="problems" role="alert">
              <b>Not classified yet:</b>
              <ul>
                {problems.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
          )}
          {result && (
            <div style={{ opacity: problems.length ? 0.4 : 1 }}>
              <p className="answer" style={{ color: DX_COLOUR[result.predicted] }}>{result.predicted}</p>
              <p className="sub">
                {pct(ranked[0][1], 0)}, ahead of {short(ranked[1][0])} by {((ranked[0][1] - ranked[1][1]) * 100).toFixed(0)} points.
                {previous && previous.predicted !== result.predicted && <> Was {short(previous.predicted)}.</>}
              </p>
              <table>
                <tbody>
                  {ranked.map(([name, p]) => {
                    const s = previous ? pts(p - (previous.probabilities[name] ?? 0), 0) : '';
                    return (
                      <tr key={name}>
                        <td className="nowrap"><Dx name={name} full={false} /></td>
                        <td style={{ width: '45%' }}><Bar value={p} colour={DX_COLOUR[name]}>{pct(p, 0)}</Bar></td>
                        <td className={`r num ${s.startsWith('+') ? 'up' : s.startsWith('−') ? 'down' : 'muted'}`} style={{ width: 40 }}>{s}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <p className="fine">
                {models.models.find((m) => m.id === result.model)?.name}, Track {track}, {result.featureCount} features
                {previous && '. Right-hand column: change in points since your last edit'}. A statistical classification,
                not a diagnosis.
              </p>
            </div>
          )}
        </aside>
      </div>

      <h2>
        Sensitivity to one finding <small>Figure 9</small>
      </h2>
      <p className="prose ink2" style={{ fontSize: '0.94rem' }}>
        Hold every other finding at the values above and move one across its whole range ({SWEEP_POINTS} points).
        Where the lines cross, the model changes its mind. Once switched on, the chart follows your edits.
      </p>
      <div className="controls">
        <label htmlFor="sweep">Finding</label>
        <select id="sweep" value={sweepKey} onChange={(e) => setSweepKey(e.target.value)}>
          {groups.map((g) => (
            <optgroup key={g} label={g}>
              {sweepable.filter((f) => f.group === g).map((f) => (
                <option key={f.key} value={f.key}>{f.label}</option>
              ))}
            </optgroup>
          ))}
        </select>
        {!sweepOn && (
          <button type="button" className="btn" onClick={() => setSweepOn(true)}>
            Draw the sweep
          </button>
        )}
      </div>
      {sweepOn && sweep && sweep.key === sweepKey && sweep.track === track ? (
        <figure>
          <Lines
            points={sweep.points}
            series={Object.keys(DX_COLOUR)}
            colours={DX_COLOUR}
            current={current[sweepKey]}
            xLabel={`${sweepF.label}${sweepF.unit ? ` (${sweepF.unit})` : ''}`}
            fmtX={(v) => val(v, sweepF)}
          />
          <figcaption>
            <b>Figure 9.</b> Probability of each class as {sweepF.label.toLowerCase()} moves from {val(sweep.range[0], sweepF)} to{' '}
            {val(sweep.range[1], sweepF)}, all else fixed. {models.models.find((m) => m.id === sweep.model)?.name}, Track {sweep.track}.
            {sweepKey === 'fever_duration_days' && ' The range stops at the symptom duration.'}
            {sweepKey === 'symptom_duration_days' && ' The range starts at the fever duration.'}
          </figcaption>
        </figure>
      ) : sweepOn ? (
        <Loading what="the sweep" />
      ) : null}
      <Note n="1">
        Tree-based models change in steps, so their lines are jagged; logistic regression gives smooth curves. Try
        both with the model menu above.
      </Note>
    </>
  );
}
