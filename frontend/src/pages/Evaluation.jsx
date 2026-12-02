import { Fragment, useState } from 'react';
import { api } from '../api';
import { DX_COLOUR, short, label } from '../content';
import { useData, Loading, Problem, Note, Dx, Choice, Bar } from '../components/bits';
import { pct, dec, val, pts } from '../format';
import { go } from '../App';
import PROFILES from '../data/classProfiles.json';

const PAGE = 12;

function wash(hex, t) {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const p = [251, 248, 241];
  return `rgb(${p.map((v, i) => Math.round(v + (c[i] - v) * t)).join(',')})`;
}

const typical = (cls, key) => {
  const v = PROFILES.classes.find((c) => c.name === cls)?.values[key];
  return v?.median ?? v?.share ?? null;
};

function RecordDetail({ s, F }) {
  const probs = Object.entries(s.probability_distribution).sort((a, b) => b[1] - a[1]);
  const rows = Object.entries(s.salient_features || {}).map(([k, x]) => {
    const t = typical(s.actual_pattern, k);
    const p = typical(s.predicted_pattern, k);
    const odd = t != null && p != null && Math.abs(x - p) < Math.abs(x - t) && Math.abs(t - p) > 0.15 * (Math.abs(t) + Math.abs(p) + 1e-9);
    return { k, x, t, p, odd };
  });
  return (
    <div className="case-detail">
      <div className="table-scroll">
        <table className="compare">
          <thead>
            <tr>
              <th>Finding</th>
              <th className="r">This record</th>
              <th className="r">Median {short(s.actual_pattern)}</th>
              <th className="r">Median {short(s.predicted_pattern)}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ k, x, t, p, odd }) => (
              <tr key={k} className={odd ? 'odd' : ''}>
                <td>{label(k)}</td>
                <td className="r num">{val(x, F[k])}</td>
                <td className="r num muted">{val(t, F[k])}</td>
                <td className="r num muted">{val(p, F[k])}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted" style={{ fontSize: '0.76rem', marginTop: 6 }}>
          The error report stores these nine findings per record. Highlighted rows are closer to the median{' '}
          {short(s.predicted_pattern)} record than to the median {short(s.actual_pattern)} record.
        </p>
      </div>
      <div>
        <table>
          <tbody>
            {probs.map(([name, p]) => (
              <tr key={name}>
                <td className="nowrap" style={{ fontSize: '0.82rem' }}>
                  <Dx name={name} full={false} />
                  {name === s.actual_pattern && <span className="green"> · true</span>}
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
  const { data, error } = useData(
    () => Promise.all([api.models(track), api.models(track === 'A' ? 'B' : 'A'), api.errors(track), api.features('B')]),
    [track],
  );
  const [mode, setMode] = useState('count');
  const [hover, setHover] = useState(null);
  const [open, setOpen] = useState(null);
  const [shown, setShown] = useState(PAGE);

  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [models, other, errs, features] = data;
  const F = Object.fromEntries(features.map((f) => [f.key, f]));
  const m = models.models.find((x) => x.id === params.model) || models.models.find((x) => x.selected);
  const isSelected = m.selected;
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
          <b>{cm[r][c]}</b> of {rowN[r]} <Dx name={K[r]} /> records were classified correctly (recall {pct(cm[r][c] / rowN[r])}).
          Of the {colN[c]} records predicted as {short(K[c])}, {pct(cm[r][c] / (colN[c] || 1))} really were (precision).
        </>
      );
    }
    return (
      <>
        <b>{cm[r][c]}</b> of {rowN[r]} <Dx name={K[r]} /> records ({pct(cm[r][c] / rowN[r])}) were predicted as <Dx name={K[c]} />.
      </>
    );
  })();

  const otherSel = other.models.find((x) => x.selected);
  const [aM, bM] = track === 'A' ? [m, otherSel] : [otherSel, m];

  const samples = errs.misclassified_samples || [];
  const filtered = cell && cell[0] !== cell[1] ? samples.filter((s) => s.actual_pattern === K[cell[0]] && s.predicted_pattern === K[cell[1]]) : samples;

  return (
    <>
      <p className="sec-no">§{no} Evaluation</p>
      <h1>Where the model goes wrong</h1>
      <p className="standfirst">
        Test-set results for one model at a time. Select any cell of the matrix to read it in words and to list the
        records behind it.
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
              <th className="matrix-axis" style={{ textAlign: 'right', verticalAlign: 'bottom' }}>true ↓ · predicted →</th>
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
                  return (
                    <td
                      key={c}
                      style={{ background: n === 0 ? 'transparent' : wash(r === c ? '#4e9a2b' : '#b4532a', t), color: t > 0.55 ? '#fff' : n === 0 ? '#c9bfa8' : '#1e2230' }}
                      onMouseEnter={() => setHover([r, c])}
                      onClick={() => pickCell(r, c)}
                      onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), pickCell(r, c))}
                      tabIndex={0}
                      aria-pressed={!!cell && cell[0] === r && cell[1] === c}
                      aria-label={`True ${K[r]}, predicted ${K[c]}: ${n}`}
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
        {readout || <span className="muted">Point at a cell to read it; select it to filter the record list below.</span>}
      </p>
      <Note n="1">
        Green cells are correct predictions, rust cells are mistakes. The two are shaded on separate scales so that
        small error counts stay visible.
      </Note>

      <div className="two wide" style={{ marginTop: 10 }}>
        <div>
          <h2>
            Per class <small>Table 4</small>
          </h2>
          <table>
            <thead>
              <tr>
                <th>Class</th>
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
            Most frequent confusions <small>Table 5</small>
          </h2>
          <table>
            <thead>
              <tr>
                <th>True</th>
                <th>Predicted as</th>
                <th className="r">Records</th>
              </tr>
            </thead>
            <tbody>
              {errs.frequent_confusions.slice(0, 8).map((c) => {
                const r = K.indexOf(c.actual);
                const k = K.indexOf(c.predicted);
                const on = cell && cell[0] === r && cell[1] === k && isSelected;
                return (
                  <tr key={`${c.actual}-${c.predicted}`} className={`clickable ${on ? 'is-picked' : ''}`} onClick={() => setParams({ model: null, cell: `${r}-${k}` })}>
                    <td className="nowrap"><Dx name={c.actual} full={false} /></td>
                    <td className="nowrap"><Dx name={c.predicted} full={false} /></td>
                    <td className="r num">{c.count}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="ink2" style={{ fontSize: '0.8rem', marginTop: 6 }}>For the selected Track {track} model. Select a row to see its records.</p>
        </div>
      </div>

      <h2>
        What the diagnostic tests add <small>Table 6</small>
      </h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Class</th>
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
        Compares {aM.name.toLowerCase()} on Track A with {bM.name.toLowerCase()} on Track B. A positive test points
        almost directly to the class, so these gains show how much the models lean on the tests rather than on the
        clinical picture.
      </Note>

      <h2>
        Misclassified records <small>Table 7</small>
      </h2>
      {!isSelected ? (
        <p className="ink2">
          The error report stores misclassified records for the selected model only.{' '}
          <button type="button" className="textlink" onClick={() => setParams({ model: null })}>
            Switch to {models.models.find((x) => x.selected).name.toLowerCase()}
          </button>
          .
        </p>
      ) : (
        <>
          <p className="ink2" style={{ fontSize: '0.9rem', maxWidth: '66ch' }}>
            {errs.total_errors} of {errs.total_test_samples} test records were misclassified ({pct(errs.overall_error_rate)}). The
            report keeps {samples.length} of them as examples.
          </p>
          {cell && cell[0] !== cell[1] && (
            <div className="filter-line" style={{ marginTop: 12 }}>
              <span>
                Showing {filtered.length} stored <b>{K[cell[0]]}</b> records predicted as <b>{K[cell[1]]}</b>
                {' '}(of {cm[cell[0]][cell[1]]} in the test set).
              </span>
              <button type="button" className="textlink" onClick={() => setParams({ cell: null })}>
                Show all {samples.length}
              </button>
            </div>
          )}
          {filtered.length === 0 ? (
            <p className="muted" style={{ marginTop: 10 }}>None of the stored examples fall in this cell.</p>
          ) : (
            <div className="table-scroll" style={{ marginTop: 12 }}>
              <table>
                <thead>
                  <tr>
                    <th>Test row</th>
                    <th>True</th>
                    <th>Predicted</th>
                    <th className="r">Confidence</th>
                    <th className="r">P(true)</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered.slice(0, shown).map((s) => (
                    <Fragment key={s.test_index}>
                      <tr className={`clickable ${open === s.test_index ? 'is-picked' : ''}`} onClick={() => setOpen(open === s.test_index ? null : s.test_index)} aria-expanded={open === s.test_index}>
                        <td className="num">{open === s.test_index ? '▾' : '▸'} {s.test_index}</td>
                        <td className="nowrap"><Dx name={s.actual_pattern} full={false} /></td>
                        <td className="nowrap"><Dx name={s.predicted_pattern} full={false} /></td>
                        <td className="r num">{pct(s.confidence, 0)}</td>
                        <td className="r num">{pct(s.probability_distribution[s.actual_pattern], 0)}</td>
                      </tr>
                      {open === s.test_index && (
                        <tr className="detail">
                          <td colSpan={5}>
                            <RecordDetail s={s} F={F} />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8 }}>
            <b>Table 7.</b> Select a record to compare it with the median record of its true and predicted class.{' '}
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
