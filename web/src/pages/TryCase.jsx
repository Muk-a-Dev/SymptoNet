import { useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../api';
import { DX_COLOUR, short } from '../content';
import { useData, Loading, Problem, Note, Dx, Bar } from '../components/bits';
import { Lines } from '../components/charts';
import { pct, pts, val } from '../format';

const roundTo = (v, step) => {
  const d = String(step).includes('.') ? String(step).split('.')[1].length : 0;
  return +(Math.round(v / step) * step).toFixed(d);
};

// Starting cases are built from the data: the median (or most common value) of each
// finding for one diagnosis, with only that diagnosis's own tests marked positive.
function buildPresets(features, cls, audit) {
  const fromValues = (get) => Object.fromEntries(features.map((f) => [f.key, get(f)]));
  const byClass = cls.classes.map((c) => ({
    id: c.name,
    label: short(c.name),
    values: fromValues((f) => {
      const v = c.values[f.key];
      if (f.kind === 'test') return f.target === c.name ? 1 : -1;
      if (f.kind === 'bin') return v.share >= 0.5 ? 1 : 0;
      if (f.kind === 'ord') return Math.round(v.mean);
      return roundTo(v.median, f.step);
    }),
  }));
  const stat = Object.fromEntries(audit.features.map((f) => [f.key, f]));
  const presets = [...byClass];
  presets.unshift({
    id: 'cohort',
    label: 'An ambiguous case (cohort medians)',
    values: fromValues((f) => {
      const s = stat[f.key];
      if (f.kind === 'test') return -1;
      if (f.kind === 'bin') return s.present >= 0.5 ? 1 : 0;
      return roundTo(s.median, f.step);
    }),
  });
  for (const p of presets) p.values.fever_days = Math.min(p.values.fever_days, p.values.days_ill);
  return presets;
}

function localProblems(values, features) {
  const out = [];
  for (const f of features) {
    const v = values[f.key];
    if (v === null) continue;
    if (v === '' || Number.isNaN(v)) out.push(`${f.label} is empty.`);
    else if (v < f.min || v > f.max) out.push(`${f.label} must be between ${f.min} and ${f.max}.`);
  }
  if (values.fever_days > values.days_ill) out.push('Days of fever cannot be more than days unwell.');
  return out;
}

function Field({ f, value, onChange, blankable }) {
  const id = `in-${f.key}`;
  if (f.kind === 'bin') {
    return (
      <label className="tick">
        <input type="checkbox" checked={value === 1} onChange={(e) => onChange(f.key, e.target.checked ? 1 : 0)} />
        {f.label}
      </label>
    );
  }
  if (f.kind === 'ord') {
    return (
      <div className="field">
        <span className="flabel" id={id}>{f.label}</span>
        <span className="steps4" role="group" aria-labelledby={id}>
          {[0, 1, 2, 3].map((n) => (
            <button key={n} type="button" aria-pressed={value === n} onClick={() => onChange(f.key, n)} title={['none', 'mild', 'moderate', 'severe'][n]}>
              {n}
            </button>
          ))}
        </span>
      </div>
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
  const blank = value === null;
  const bad = !blank && (value === '' || value < f.min || value > f.max);
  return (
    <div className={`field ${bad ? 'bad' : ''}`}>
      <label htmlFor={id}>
        {f.label} {f.unit && <span className="unit">({f.unit})</span>}
      </label>
      <input
        id={id} type="number" inputMode="decimal" min={f.min} max={f.max} step={f.step}
        value={blank ? '' : value} disabled={blank}
        placeholder={blank ? 'not sent' : ''}
        onChange={(e) => onChange(f.key, e.target.value === '' ? '' : Number(e.target.value))}
      />
      {blankable && (
        <label className="blank">
          <input type="checkbox" checked={blank} onChange={(e) => onChange(f.key, e.target.checked ? null : f.min)} />
          not sent
        </label>
      )}
    </div>
  );
}

export default function TryCase({ track, no }) {
  const { data, error } = useData(() => Promise.all([api.schema(), api.classes(), api.audit(), api.models(track)]), [track]);
  const [values, setValues] = useState(null);
  const [preset, setPreset] = useState('cohort');
  const [modelId, setModelId] = useState('');
  const [result, setResult] = useState(null);
  const [previous, setPrevious] = useState(null);
  const [problems, setProblems] = useState([]);
  const [busy, setBusy] = useState(false);
  const [sweepKey, setSweepKey] = useState('platelets');
  const [sweep, setSweep] = useState(null);
  const [sweepOn, setSweepOn] = useState(false);
  const seq = useRef(0);
  const last = useRef(null);

  const features = useMemo(() => (data ? data[0].features.filter((f) => data[0].tracks[track].features.includes(f.key)) : []), [data, track]);
  const presets = useMemo(() => (data ? buildPresets(data[0].features, data[1], data[2]) : []), [data]);
  const current = values || presets.find((p) => p.id === preset)?.values;
  const model = modelId || data?.[3].selected;

  // Classify shortly after any change.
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
        const res = await api.predict({ track, model, values: current });
        if (id !== seq.current) return;
        // Only move "previous" on when the answer actually changed (not on a plain re-run).
        const same = last.current && JSON.stringify(last.current.probabilities) === JSON.stringify(res.probabilities) && last.current.model === res.model;
        if (!same) {
          setPrevious(last.current && last.current.track === res.track && last.current.model === res.model ? last.current : null);
          last.current = res;
        }
        setResult(res);
        setProblems([]);
        if (sweepOn) {
          const sw = await api.sweep({ track, model, values: current, feature: sweepKey, points: 30 });
          if (id === seq.current) setSweep(sw);
        }
      } catch (e) {
        if (id === seq.current) setProblems(e.problems || [e.message]);
      } finally {
        if (id === seq.current) setBusy(false);
      }
    }, 300);
    return () => clearTimeout(t);
  }, [current, model, track, features, sweepOn, sweepKey]);

  if (error) return <Problem error={error} />;
  if (!data || !current) return <Loading what="the form" />;
  const [schema, , , models] = data;

  const change = (key, v) => setValues({ ...current, [key]: v });
  const load = (id) => {
    setPreset(id);
    setValues(null);
  };
  const groups = [...new Set(features.map((f) => f.group))];
  const sweepable = features.filter((f) => f.kind === 'num' || f.kind === 'ord');
  const sweepF = schema.features.find((f) => f.key === sweepKey);

  const ranked = result ? Object.entries(result.probabilities) : [];
  const runnerUp = ranked[1];

  return (
    <>
      <p className="sec-no">§{no} Try a case</p>
      <h1>Enter a case and watch the probabilities move</h1>
      <p className="standfirst">
        Change any finding and the model reruns as you edit. The first starting case takes the median of every
        finding across the whole cohort, so it sits between diagnoses; the others are the typical case of one
        diagnosis, which the models find easy. Real patients are rarely typical.
      </p>

      <div className="controls wide">
        <label htmlFor="preset">Start from</label>
        <select id="preset" value={values ? '' : preset} onChange={(e) => load(e.target.value)}>
          {values && <option value="">(edited)</option>}
          {presets.map((p) => (
            <option key={p.id} value={p.id}>
              {p.id === 'cohort' ? p.label : `Typical ${p.label.toLowerCase().replace('covid', 'COVID')}`}
            </option>
          ))}
        </select>
        <label htmlFor="cmodel">Model</label>
        <select id="cmodel" value={model} onChange={(e) => setModelId(e.target.value)}>
          {models.models.filter((m) => m.id !== 'baseline').map((m) => (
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
                  <Field key={f.key} f={f} value={current[f.key]} onChange={change} blankable={schema.may_be_blank.includes(f.key)} />
                ))}
              </div>
            </fieldset>
          ))}
          {track === 'A' && (
            <p className="muted" style={{ fontSize: '0.86rem' }}>
              Specific test results are not used on Track A. Switch to Track B in the side panel to enter them.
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
                {pct(ranked[0][1], 0)}, ahead of {short(runnerUp[0])} by {(result.margin * 100).toFixed(0)} points.
                {previous && previous.predicted !== result.predicted && <> Was {short(previous.predicted)}.</>}
              </p>
              <table>
                <tbody>
                  {ranked.map(([name, p]) => {
                    const d = previous ? p - (previous.probabilities[name] ?? 0) : 0;
                    const s = pts(d, 0);
                    return (
                      <tr key={name}>
                        <td className="nowrap"><Dx name={name} full={false} /></td>
                        <td style={{ width: '45%' }}><Bar value={p} colour={DX_COLOUR[name]}>{pct(p, 0)}</Bar></td>
                        <td className={`r num ${s.startsWith('+') ? 'up' : s.startsWith('−') ? 'down' : 'muted'}`} style={{ width: 40 }}>
                          {previous ? s : ''}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <p className="fine">
                {models.models.find((m) => m.id === result.model).name}, Track {track}
                {previous && '. Right-hand column: change in points since your last edit'}
                {result.blank.length > 0 && `. Filled in for blank results: ${result.blank.join(', ')}`}. A classification of
                simulated patterns, not a diagnosis.
              </p>
            </div>
          )}
        </aside>
      </div>

      <h2>
        Sensitivity to one finding <small>Figure 10</small>
      </h2>
      <p className="prose ink2" style={{ fontSize: '0.94rem' }}>
        Hold every other finding at the values above and move one across its whole range. Where the lines cross, the
        model changes its mind. Once switched on, the chart follows your edits.
      </p>
      <div className="controls">
        <label htmlFor="sweep">Finding</label>
        <select id="sweep" value={sweepKey} onChange={(e) => setSweepKey(e.target.value)}>
          {groups.map((g) => (
            <optgroup key={g} label={g}>
              {sweepable.filter((f) => f.group === g).map((f) => (
                <option key={f.key} value={f.key}>
                  {f.label}
                </option>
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
      {sweepOn && sweep && sweep.feature === sweepKey ? (
        <figure>
          <Lines
            points={sweep.points}
            series={schema.classes}
            colours={DX_COLOUR}
            current={current[sweepKey]}
            xLabel={`${sweepF.label}${sweepF.unit ? ` (${sweepF.unit})` : ''}`}
            fmtX={(v) => val(v, sweepF)}
          />
          <figcaption>
            <b>Figure 10.</b> Probability of each diagnosis as {sweepF.label.toLowerCase()} moves from {val(sweep.range[0], sweepF)} to{' '}
            {val(sweep.range[1], sweepF)}, all else fixed. {models.models.find((m) => m.id === sweep.model).name}, Track {track}.
            {sweepKey === 'fever_days' && ' The range stops at the number of days unwell.'}
            {sweepKey === 'days_ill' && ' The range starts at the number of days of fever.'}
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
