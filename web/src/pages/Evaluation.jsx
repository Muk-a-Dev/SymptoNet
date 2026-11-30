import { Fragment, useState } from 'react';
import { api } from '../api';
import { DX_COLOUR, short } from '../content';
import { useData, Loading, Problem, Note, Dx, Choice, Bar } from '../components/bits';
import { Reliability } from '../components/charts';
import { pct, dec, val, pts } from '../format';
import { go } from '../App';

const PAGE = 12;

// Blend paper toward a colour; t in 0..1.
function wash(hex, t) {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const p = [251, 248, 241];
  return `rgb(${p.map((v, i) => Math.round(v + (c[i] - v) * t)).join(',')})`;
}

function typical(cls, name, f) {
  const v = cls.classes.find((c) => c.name === name)?.values[f.key];
  if (!v) return null;
  if (f.kind === 'bin') return v.share;
  if (f.kind === 'ord') return v.mean;
  if (f.kind === 'test') return v.positive_if_done;
  return v.median;
}

function CaseDetail({ c, features, cls }) {
  const rows = features.map((f) => {
    const x = c.values[f.key];
    const t = typical(cls, c.true, f);
    const p = typical(cls, c.predicted, f);
    // A finding "points the wrong way" when it sits clearly nearer the predicted diagnosis.
    const odd = x != null && t != null && p != null && f.kind !== 'test' && Math.abs(x - p) < Math.abs(x - t) && Math.abs(t - p) > 0.15 * (Math.abs(t) + Math.abs(p) + 1e-9);
    return { f, x, t, p, odd };
  });
  const fmtT = (v, f) => (v == null ? '–' : f.kind === 'bin' ? pct(v, 0) : f.kind === 'ord' ? v.toFixed(1) : f.kind === 'test' ? `${pct(v, 0)} pos.` : val(v, f));
  const probs = Object.entries(c.probs).sort((a, b) => b[1] - a[1]);
  return (
    <div className="case-detail">
      <div className="table-scroll">
        <table className="compare">
          <thead>
            <tr>
              <th>Finding</th>
              <th className="r">This case</th>
              <th className="r">Typical {short(c.true)}</th>
              <th className="r">Typical {short(c.predicted)}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ f, x, t, p, odd }) => (
              <tr key={f.key} className={odd ? 'odd' : ''}>
                <td>{f.label}</td>
                <td className="r num">{val(x, f)}</td>
                <td className="r num muted">{fmtT(t, f)}</td>
                <td className="r num muted">{fmtT(p, f)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted" style={{ fontSize: '0.76rem', marginTop: 6 }}>
          Highlighted rows are findings closer to the typical {short(c.predicted)} case than to the typical {short(c.true)} case.
          Typical = median, share with the finding, or mean severity.
        </p>
      </div>
      <div>
        <table>
          <tbody>
            {probs.map(([name, p]) => (
              <tr key={name}>
                <td className="nowrap" style={{ fontSize: '0.82rem' }}>
                  <Dx name={name} full={false} />
                  {name === c.true && <span className="green"> · true</span>}
                </td>
                <td style={{ width: '55%' }}>
                  <Bar value={p} colour={DX_COLOUR[name]}>{pct(p, 0)}</Bar>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function Evaluation({ track, params, no }) {
  const meta = useData(() => Promise.all([api.models(track), api.models(track === 'A' ? 'B' : 'A'), api.schema(), api.classes()]), [track]);
  const modelId = params.model || meta.data?.[0].selected;
  const errs = useData(() => (modelId && modelId !== 'baseline' ? api.errors(track, modelId) : Promise.resolve(null)), [track, modelId]);
  const [mode, setMode] = useState('count');
  const [hover, setHover] = useState(null);
  const [open, setOpen] = useState(null);
  const [shown, setShown] = useState(PAGE);

  if (meta.error) return <Problem error={meta.error} />;
  if (!meta.data) return <Loading />;
  const [models, other, schema, cls] = meta.data;
  const m = models.models.find((x) => x.id === modelId) || models.models.find((x) => x.selected);
  const K = models.classes;
  const cm = m.confusion;
  const rowN = cm.map((r) => r.reduce((a, b) => a + b, 0));
  const colN = K.map((_, j) => cm.reduce((s, r) => s + r[j], 0));
  const total = rowN.reduce((a, b) => a + b, 0);
  const correct = cm.reduce((s, r, i) => s + r[i], 0);
  const cell = params.cell ? params.cell.split('-').map(Number) : null;
  const focus = hover || cell;
  const v = (r, c) => (mode === 'row' ? cm[r][c] / (rowN[r] || 1) : cm[r][c]);
  const maxOff = Math.max(1e-9, ...cm.flatMap((r, i) => r.map((_, j) => (i === j ? 0 : v(i, j)))));
  const maxDiag = Math.max(...cm.map((_, i) => v(i, i)));

  const setParams = (next) => {
    const p = { ...params, ...next };
    Object.keys(p).forEach((k) => p[k] == null && delete p[k]);
    go('evaluation', p);
    setOpen(null);
    setShown(PAGE);
  };
  const pickCell = (r, c) => setParams({ cell: cell && cell[0] === r && cell[1] === c ? null : `${r}-${c}` });

  const readout = (() => {
    if (!focus) return null;
    const [r, c] = focus;
    if (r === c) {
      return (
        <>
          <b>{cm[r][c]}</b> of {rowN[r]} <Dx name={K[r]} /> cases were classified correctly (recall {pct(cm[r][c] / rowN[r])}). Of the{' '}
          {colN[c]} cases the model called {short(K[c])}, {pct(cm[r][c] / (colN[c] || 1))} really were (precision).
        </>
      );
    }
    return (
      <>
        <b>{cm[r][c]}</b> of {rowN[r]} <Dx name={K[r]} /> cases ({pct(cm[r][c] / rowN[r])}) were called <Dx name={K[c]} />.
      </>
    );
  })();

  const otherSel = other.models.find((x) => x.selected);
  const [aM, bM] = track === 'A' ? [m, otherSel] : [otherSel, m];

  const cases = errs.data?.cases || [];
  const filtered = cell && cell[0] !== cell[1] ? cases.filter((c) => c.true === K[cell[0]] && c.predicted === K[cell[1]]) : cases;
  const byProfile = ['typical', 'borrowed', 'atypical'].map((p) => {
    const n = errs.data?.test_profiles?.[p] || 0;
    const wrong = cases.filter((c) => c.profile === p).length;
    return { p, n, wrong, rate: n ? wrong / n : 0 };
  });
  const features = schema.features.filter((f) => models.features.includes(f.key));

  return (
    <>
      <p className="sec-no">§{no} Evaluation</p>
      <h1>Where the model goes wrong, and how sure it was</h1>
      <p className="standfirst">
        Test-set results for one model at a time. Select any cell of the matrix to read it in words and to list the
        cases behind it.
      </p>

      <div className="controls wide">
        <label htmlFor="model">Model</label>
        <select id="model" value={m.id} onChange={(e) => setParams({ model: e.target.value, cell: null })}>
          {models.models.map((x) => (
            <option key={x.id} value={x.id}>
              {x.name}
              {x.selected ? ' (selected)' : ''}
            </option>
          ))}
        </select>
        <Choice label="Cell values" value={mode} onChange={setMode} options={[['count', 'Counts'], ['row', 'Row %']]} />
        <span className="muted" style={{ fontSize: '0.84rem' }}>
          {correct} of {total} correct · macro-F1 {dec(m.test.macro_f1)}
        </span>
      </div>

      <h2 style={{ marginTop: 10 }}>
        Confusion matrix <small>Figure 6</small>
      </h2>
      <div className="table-scroll">
        <table className="matrix" onMouseLeave={() => setHover(null)}>
          <thead>
            <tr>
              <th className="matrix-axis" style={{ textAlign: 'right', verticalAlign: 'bottom' }}>
                true ↓ · called →
              </th>
              {K.map((k, j) => (
                <th key={k} className={focus && focus[1] === j ? 'on-axis' : ''}>
                  <span>{short(k)}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {cm.map((row, r) => (
              <tr key={K[r]}>
                <th className={focus && focus[0] === r ? 'on-axis' : ''}>
                  <Dx name={K[r]} full={false} />
                </th>
                {row.map((n, c) => {
                  const x = v(r, c);
                  const t = n === 0 ? 0 : r === c ? 0.2 + 0.65 * (x / maxDiag) : 0.12 + 0.75 * (x / maxOff);
                  const bg = n === 0 ? 'transparent' : wash(r === c ? '#4e9a2b' : '#b4532a', t);
                  return (
                    <td
                      key={c}
                      style={{ background: bg, color: t > 0.55 ? '#fff' : n === 0 ? '#c9bfa8' : '#1e2230' }}
                      onMouseEnter={() => setHover([r, c])}
                      onClick={() => pickCell(r, c)}
                      onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), pickCell(r, c))}
                      tabIndex={0}
                      aria-pressed={!!cell && cell[0] === r && cell[1] === c}
                      aria-label={`True ${K[r]}, called ${K[c]}: ${n}`}
                    >
                      {mode === 'row' ? (x * 100).toFixed(0) : n}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="readout" aria-live="polite">
        {readout || <span className="muted">Point at a cell to read it; select it to filter the case list below.</span>}
      </p>
      <Note n="1">
        Green cells are correct calls, rust cells are mistakes. The two are shaded on separate scales so that small
        error counts stay visible.
      </Note>

      <div className="two wide" style={{ marginTop: 10 }}>
        <div>
          <h2>
            Per diagnosis <small>Table 4</small>
          </h2>
          <table>
            <thead>
              <tr>
                <th>Diagnosis</th>
                <th>Recall</th>
                <th>Precision</th>
                <th className="r">F1</th>
              </tr>
            </thead>
            <tbody>
              {K.map((k, i) => {
                const pc = m.per_class[k];
                return (
                  <tr key={k} className={`clickable ${focus && focus[0] === i && focus[1] === i ? 'is-picked' : ''}`} onClick={() => pickCell(i, i)}>
                    <td className="nowrap"><Dx name={k} full={false} /></td>
                    <td style={{ minWidth: 90 }}><Bar value={pc.recall} colour="#4e9a2b">{pct(pc.recall, 0)}</Bar></td>
                    <td style={{ minWidth: 90 }}><Bar value={pc.precision} colour="#1e2230">{pct(pc.precision, 0)}</Bar></td>
                    <td className="r num">{dec(pc.f1, 2)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div>
          <h2>
            Is the confidence honest? <small>Figure 7</small>
          </h2>
          <Reliability bins={m.calibration} />
          <p style={{ fontSize: '0.82rem', marginTop: 6 }} className="ink2">
            <b>Figure 7.</b> Each dot is a band of cases grouped by the model's top probability; its height is how
            often the top class was right. On the dashed line, confidence matches reality. Average gap (calibration
            error): <b className="num">{dec(m.test.ece)}</b>.
          </p>
        </div>
      </div>

      <h2>
        What the specific tests add <small>Table 5</small>
      </h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Diagnosis</th>
              <th className="r">F1, Track A</th>
              <th className="r">F1, Track B</th>
              <th className="r">Change (points)</th>
            </tr>
          </thead>
          <tbody>
            {K.map((k) => {
              const d = bM.per_class[k].f1 - aM.per_class[k].f1;
              return (
                <tr key={k}>
                  <td><Dx name={k} /></td>
                  <td className="r num">{dec(aM.per_class[k].f1, 2)}</td>
                  <td className="r num">{dec(bM.per_class[k].f1, 2)}</td>
                  <td className={`r num ${d > 0.005 ? 'up' : d < -0.005 ? 'down' : 'muted'}`}>{pts(d)}</td>
                </tr>
              );
            })}
            <tr>
              <td><b>Macro average</b></td>
              <td className="r num"><b>{dec(aM.test.macro_f1, 2)}</b></td>
              <td className="r num"><b>{dec(bM.test.macro_f1, 2)}</b></td>
              <td className="r num"><b>{pts(bM.test.macro_f1 - aM.test.macro_f1)}</b></td>
            </tr>
          </tbody>
        </table>
      </div>
      <Note n="2">
        Compares {aM.name.toLowerCase()} on Track A with {bM.name.toLowerCase()} on Track B. The test results are
        simulated from the true diagnosis, so these gains show the size of a shortcut, not better reasoning.
      </Note>

      <h2>
        The mistakes, case by case <small>Table 6</small>
      </h2>
      {m.id === 'baseline' ? (
        <p className="muted">The chance baseline is wrong most of the time by design; its cases are not listed.</p>
      ) : errs.error ? (
        <Problem error={errs.error} />
      ) : !errs.data ? (
        <Loading what="cases" />
      ) : (
        <>
          <div className="table-scroll" style={{ maxWidth: 520 }}>
            <table>
              <thead>
                <tr>
                  <th>How the case was simulated</th>
                  <th className="r">Test cases</th>
                  <th className="r">Misclassified</th>
                </tr>
              </thead>
              <tbody>
                {byProfile.map((x) => (
                  <tr key={x.p}>
                    <td style={{ textTransform: 'capitalize' }}>{x.p}</td>
                    <td className="r num">{x.n}</td>
                    <td style={{ minWidth: 140 }}><Bar value={x.rate} max={Math.max(...byProfile.map((y) => y.rate), 0.01)} colour="#b4532a">{pct(x.rate)}</Bar></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Note n="3">
            If the model has learned the profiles rather than noise, its errors should pile up in the borrowed and
            atypical cases, the ones made hard on purpose.
          </Note>

          {cell && cell[0] !== cell[1] && (
            <div className="filter-line" style={{ marginTop: 18 }}>
              <span>
                Showing {filtered.length} <b>{K[cell[0]]}</b> cases called <b>{K[cell[1]]}</b>.
              </span>
              <button type="button" className="textlink" onClick={() => setParams({ cell: null })}>
                Show all {cases.length}
              </button>
            </div>
          )}
          <div className="table-scroll" style={{ marginTop: 14 }}>
            <table>
              <thead>
                <tr>
                  <th>Case</th>
                  <th>True</th>
                  <th>Called</th>
                  <th className="r">Confidence</th>
                  <th className="r">P(true)</th>
                  <th>Profile</th>
                </tr>
              </thead>
              <tbody>
                {filtered.slice(0, shown).map((c) => (
                  <Fragment key={c.case_id}>
                    <tr className={`clickable ${open === c.case_id ? 'is-picked' : ''}`} onClick={() => setOpen(open === c.case_id ? null : c.case_id)} aria-expanded={open === c.case_id}>
                      <td className="num">{open === c.case_id ? '▾' : '▸'} {c.case_id}</td>
                      <td className="nowrap"><Dx name={c.true} full={false} /></td>
                      <td className="nowrap"><Dx name={c.predicted} full={false} /></td>
                      <td className="r num">{pct(c.probs[c.predicted], 0)}</td>
                      <td className="r num">{pct(c.probs[c.true], 0)}</td>
                      <td><span className="profile-tag">{c.profile}</span></td>
                    </tr>
                    {open === c.case_id && (
                      <tr className="detail">
                        <td colSpan={6}>
                          <CaseDetail c={c} features={features} cls={cls} />
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
          <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8 }}>
            <b>Table 6.</b> {filtered.length} misclassified test cases for {m.name.toLowerCase()}. Select a case to compare
            its findings with the typical case of each diagnosis.{' '}
            {filtered.length > shown && (
              <button type="button" className="textlink" onClick={() => setShown(shown + PAGE)}>
                Show {Math.min(PAGE, filtered.length - shown)} more
              </button>
            )}
          </p>
        </>
      )}
    </>
  );
}
