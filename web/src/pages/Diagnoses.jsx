import { Fragment } from 'react';
import { api } from '../api';
import { DX_COLOUR, DX_TEXT, short } from '../content';
import { useData, useSort, Loading, Problem, Note, Dx } from '../components/bits';
import { RangeRows } from '../components/charts';
import { pct, val } from '../format';
import { go } from '../App';

// The findings shown in the cross-diagnosis table.
const TABLE_KEYS = ['days_ill', 'fever_days', 'cough_days', 'temp_c', 'spo2', 'platelets', 'wbc', 'haemoglobin', 'alt', 'bilirubin'];

// A single number per diagnosis for any feature: median, share present, or mean severity.
function centre(v, f) {
  if (!v) return null;
  if (f.kind === 'bin') return v.share;
  if (f.kind === 'ord') return v.mean;
  return v.median;
}

function centreLabel(v, f) {
  if (f.kind === 'bin') return pct(v, 0);
  if (f.kind === 'ord') return `${v.toFixed(1)}/3`;
  return `${val(v, f)}${f.unit && f.unit.length < 4 ? ` ${f.unit}` : ''}`;
}

export default function Diagnoses({ track, params, no }) {
  const { data, error } = useData(() => Promise.all([api.classes(), api.schema(), api.models(track)]), [track]);
  const picked = params.dx && DX_COLOUR[params.dx] ? params.dx : 'Dengue';
  const [rows, head] = useSort(data ? data[0].classes : []);

  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [cls, schema, models] = data;
  const F = Object.fromEntries(schema.features.map((f) => [f.key, f]));
  const me = cls.classes.find((c) => c.name === picked);
  const others = cls.classes.filter((c) => c.name !== picked);

  // Signature: the clinical findings where this diagnosis sits furthest from the rest,
  // measured in units of the spread of the other diagnoses' centres.
  const clinical = schema.features.filter((f) => f.kind !== 'test' && f.key !== 'sex_male' && f.key !== 'age');
  const scored = clinical.map((f) => {
    const mine = centre(me.values[f.key], f);
    const rest = others.map((o) => centre(o.values[f.key], f));
    const avg = rest.reduce((a, b) => a + b, 0) / rest.length;
    const sd = Math.sqrt(rest.reduce((a, b) => a + (b - avg) ** 2, 0) / rest.length) || 1e-9;
    const all = [mine, ...rest];
    const v = me.values[f.key];
    return {
      key: f.key, label: f.label, z: Math.abs(mine - avg) / sd,
      v: mine, q1: v.q1 ?? null, q3: v.q3 ?? null,
      lo: Math.min(...all, v.q1 ?? Infinity), hi: Math.max(...all, v.q3 ?? -Infinity),
      valueLabel: centreLabel(mine, f),
      others: others.map((o) => ({ name: o.name, v: centre(o.values[f.key], f), label: centreLabel(centre(o.values[f.key], f), f) })),
    };
  });
  const signature = scored.sort((a, b) => b.z - a.z).slice(0, 8);

  // Confusions involving this diagnosis, from the selected model's test results.
  const m = models.models.find((x) => x.selected);
  const i = models.classes.indexOf(picked);
  const support = m.confusion[i].reduce((a, b) => a + b, 0);
  const mistakenAs = m.confusion[i]
    .map((n, j) => ({ name: models.classes[j], n, j }))
    .filter((x) => x.j !== i && x.n > 0)
    .sort((a, b) => b.n - a.n)
    .slice(0, 3);
  const calledFrom = models.classes
    .map((name, r) => ({ name, n: m.confusion[r][i], r }))
    .filter((x) => x.r !== i && x.n > 0)
    .sort((a, b) => b.n - a.n)
    .slice(0, 3);

  const pick = (name) => go('diagnoses', { dx: name });
  const colour = DX_COLOUR[picked];

  return (
    <>
      <p className="sec-no">§{no} Diagnoses</p>
      <h1>How each diagnosis looks in the data</h1>
      <p className="standfirst">
        Each diagnosis was simulated from a profile written from textbook descriptions. The figures on this page are
        measured from the generated cases, so they include the borrowed and atypical ones.
      </p>

      <div className="dx-tabs wide" role="group" aria-label="Diagnosis">
        {cls.classes.map((c) => (
          <button key={c.name} type="button" aria-pressed={c.name === picked} onClick={() => pick(c.name)} style={{ '--c': DX_COLOUR[c.name] }}>
            {short(c.name)}
          </button>
        ))}
      </div>

      <h2 style={{ marginTop: 0 }}>
        <Dx name={picked} />
      </h2>
      <p className="prose">{DX_TEXT[picked]}</p>
      <Note>
        <b>{me.n} cases</b>: {me.profiles.typical ?? 0} typical, {me.profiles.borrowed ?? 0} borrowed,{' '}
        {me.profiles.atypical ?? 0} atypical.
      </Note>

      <h3>Where it stands apart</h3>
      <figure>
        <RangeRows rows={signature} colour={colour} />
        <figcaption>
          <b>Figure 3.</b> The eight findings on which {picked.toLowerCase().replace('covid', 'COVID')} differs most from
          the other diagnoses. The dot is this diagnosis (median, share with the finding, or mean severity); the shaded
          band is its middle half; grey ticks are the other six diagnoses.
        </figcaption>
      </figure>

      <div className="two" style={{ marginTop: 26 }}>
        <div>
          <h3 style={{ marginTop: 0 }}>Most often mistaken for</h3>
          {mistakenAs.length ? (
            <table>
              <tbody>
                {mistakenAs.map((x) => (
                  <tr key={x.name} className="clickable" onClick={() => go('evaluation', { track, cell: `${i}-${x.j}` })}>
                    <td><Dx name={x.name} /></td>
                    <td className="r num">{x.n} of {support}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="muted">No errors on the test set.</p>
          )}
        </div>
        <div>
          <h3 style={{ marginTop: 0 }}>Other diagnoses called {short(picked)}</h3>
          {calledFrom.length ? (
            <table>
              <tbody>
                {calledFrom.map((x) => (
                  <tr key={x.name} className="clickable" onClick={() => go('evaluation', { track, cell: `${x.r}-${i}` })}>
                    <td><Dx name={x.name} /></td>
                    <td className="r num">{x.n} {x.n === 1 ? 'case' : 'cases'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="muted">None on the test set.</p>
          )}
        </div>
      </div>
      <Note>
        From the test set, using the selected Track {track} model ({m.name.toLowerCase()}). Select a row to open those
        cases in §4.
      </Note>

      <h2>
        All seven side by side <small>Table 2</small>
      </h2>
      <div className="table-scroll wide">
        <table>
          <thead>
            <tr>
              {head('name', 'Diagnosis', { asc: true })}
              {TABLE_KEYS.map((k) => (
                <Fragment key={k}>
                  {head(k, F[k].label, {
                    get: (c) => c.values[k].median,
                    cls: 'r',
                    style: { whiteSpace: 'normal', minWidth: 64 },
                    extra: <div className="muted" style={{ fontWeight: 400, fontSize: '0.72rem' }}>{F[k].unit}</div>,
                  })}
                </Fragment>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.name} className={`clickable ${c.name === picked ? 'is-picked' : ''}`} onClick={() => pick(c.name)}>
                <td className="nowrap"><Dx name={c.name} full={false} /></td>
                {TABLE_KEYS.map((k) => {
                  const col = cls.classes.map((x) => x.values[k].median);
                  const v = c.values[k].median;
                  const hi = v === Math.max(...col);
                  const lo = v === Math.min(...col);
                  return (
                    <td key={k} className={`r num ${hi ? 'rust' : lo ? 'green' : ''}`} style={hi || lo ? { fontWeight: 600 } : undefined}>
                      {val(v, F[k])}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8 }}>
        <b>Table 2.</b> Median of each finding per diagnosis. Highest in each column in <span className="rust">rust</span>,
        lowest in <span className="green">green</span>. Select a column heading to sort.
      </p>
    </>
  );
}
