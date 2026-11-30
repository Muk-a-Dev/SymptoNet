import { Fragment } from 'react';
import { api } from '../api';
import { DX_COLOUR, DX_TEXT, short } from '../content';
import { useData, useSort, Loading, Problem, Note, Dx } from '../components/bits';
import { RangeRows } from '../components/charts';
import { pct, val } from '../format';
import { go } from '../App';
import PROFILES from '../data/classProfiles.json';

const TABLE_KEYS = [
  'symptom_duration_days', 'fever_duration_days', 'cough_duration_days', 'temperature_c', 'oxygen_saturation_percent',
  'platelet_count', 'wbc_count', 'hemoglobin_g_dl', 'alt_u_l', 'bilirubin_mg_dl',
];

// One number per class for a feature: median, or share with the finding.
const centre = (v, f) => (f.kind === 'bin' ? v.share : v.median);
const centreLabel = (v, f) => (f.kind === 'bin' ? pct(v, 0) : val(v, f));

export default function Diagnoses({ track, params, no }) {
  const { data, error } = useData(() => Promise.all([api.features('B'), api.models(track)]), [track]);
  const picked = params.dx && DX_COLOUR[params.dx] ? params.dx : 'Dengue';
  const [rows, head] = useSort(PROFILES.classes);

  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [features, models] = data;
  const F = Object.fromEntries(features.map((f) => [f.key, f]));
  const me = PROFILES.classes.find((c) => c.name === picked);
  const others = PROFILES.classes.filter((c) => c.name !== picked);

  // The findings on which this class sits furthest from the others, measured in
  // units of the spread of the other classes' centres.
  const clinical = features.filter((f) => f.kind !== 'test' && f.key !== 'age_years');
  const signature = clinical
    .map((f) => {
      const v = me.values[f.key];
      const mine = centre(v, f);
      const rest = others.map((o) => centre(o.values[f.key], f));
      const avg = rest.reduce((s, x) => s + x, 0) / rest.length;
      const sd = Math.sqrt(rest.reduce((s, x) => s + (x - avg) ** 2, 0) / rest.length) || 1e-9;
      const all = [mine, ...rest];
      return {
        key: f.key, label: f.label, z: Math.abs(mine - avg) / sd, v: mine,
        q1: v.q1 ?? null, q3: v.q3 ?? null,
        lo: Math.min(...all, v.q1 ?? Infinity), hi: Math.max(...all, v.q3 ?? -Infinity),
        valueLabel: centreLabel(mine, f),
        others: others.map((o) => ({ name: o.name, v: centre(o.values[f.key], f), label: centreLabel(centre(o.values[f.key], f), f) })),
      };
    })
    .sort((x, y) => y.z - x.z)
    .slice(0, 8);

  const m = models.models.find((x) => x.selected);
  const K = models.classes;
  const i = K.indexOf(picked);
  const support = m.confusion[i].reduce((s, x) => s + x, 0);
  const mistakenAs = m.confusion[i].map((n, j) => ({ name: K[j], n, j })).filter((x) => x.j !== i && x.n > 0).sort((x, y) => y.n - x.n).slice(0, 3);
  const calledFrom = K.map((name, r) => ({ name, n: m.confusion[r][i], r })).filter((x) => x.r !== i && x.n > 0).sort((x, y) => y.n - x.n).slice(0, 3);
  const pick = (name) => go('diagnoses', { dx: name });

  return (
    <>
      <p className="sec-no">§{no} Diagnoses</p>
      <h1>How each class looks in the data</h1>
      <p className="standfirst">
        Figures on this page are measured from the {PROFILES.rows.toLocaleString('en-GB')} records in{' '}
        <code className="mono">{PROFILES.source.split('/').at(-1)}</code>, including the records generated with
        overlapping or atypical profiles.
      </p>

      <div className="dx-tabs wide" role="group" aria-label="Class">
        {Object.keys(DX_COLOUR).map((c) => (
          <button key={c} type="button" aria-pressed={c === picked} onClick={() => pick(c)} style={{ '--c': DX_COLOUR[c] }}>
            {short(c)}
          </button>
        ))}
      </div>

      <h2 style={{ marginTop: 0 }}>
        <Dx name={picked} />
      </h2>
      <p className="prose">{DX_TEXT[picked]}</p>
      <Note>
        <b>{me.n} records</b> in this class.
      </Note>

      <h3>Where it stands apart</h3>
      <figure>
        <RangeRows rows={signature} colour={DX_COLOUR[picked]} />
        <figcaption>
          <b>Figure 3.</b> The eight findings on which this class differs most from the others. The dot is its median
          (or the share of records with the finding); the shaded band is its middle half; grey ticks are the other six
          classes.
        </figcaption>
      </figure>

      <div className="two" style={{ marginTop: 26 }}>
        <div>
          <h3 style={{ marginTop: 0 }}>Most often mistaken for</h3>
          {mistakenAs.length ? (
            <table>
              <tbody>
                {mistakenAs.map((x) => (
                  <tr key={x.name} className="clickable" onClick={() => go('evaluation', { cell: `${i}-${x.j}` })}>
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
          <h3 style={{ marginTop: 0 }}>Other classes predicted as {short(picked)}</h3>
          {calledFrom.length ? (
            <table>
              <tbody>
                {calledFrom.map((x) => (
                  <tr key={x.name} className="clickable" onClick={() => go('evaluation', { cell: `${x.r}-${i}` })}>
                    <td><Dx name={x.name} /></td>
                    <td className="r num">{x.n} {x.n === 1 ? 'record' : 'records'}</td>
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
        Test-set results of the selected Track {track} model ({m.name.toLowerCase()}). Select a row to open those
        records in §4.
      </Note>

      <h2>
        All seven side by side <small>Table 2</small>
      </h2>
      <div className="table-scroll wide">
        <table>
          <thead>
            <tr>
              {head('name', 'Class', { asc: true })}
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
                  const col = PROFILES.classes.map((x) => x.values[k].median);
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
        <b>Table 2.</b> Median of each finding per class. Highest in each column in <span className="rust">rust</span>,
        lowest in <span className="green">green</span>. Select a column heading to sort, a row to view the class.
      </p>
    </>
  );
}
