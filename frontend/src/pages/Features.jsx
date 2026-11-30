import { useState } from 'react';
import { api } from '../api';
import { DX_COLOUR, label, modelName, short } from '../content';
import { useData, Loading, Problem, Note, Choice, Dx } from '../components/bits';
import { HBars, BoxGlyph } from '../components/charts';
import { pct, val } from '../format';

// Lighter tints of the group colours.
const GROUP_COLOUR = {
  'History and exposure': '#b599a9',
  'Symptoms and vital signs': '#e0c486',
  'Blood count and inflammation': '#89b4ae',
  'Liver tests': '#93aab8',
  'Diagnostic tests': '#d49d83',
};

export default function Features({ track, no }) {
  const { data, error } = useData(() => Promise.all([api.importance(track), api.features(track), api.quality()]), [track]);
  const [kind, setKind] = useState('perm');
  const [topN, setTopN] = useState(15);
  const [q, setQ] = useState('');
  const [group, setGroup] = useState('All');
  const [flash, setFlash] = useState(null);
  const [coefDx, setCoefDx] = useState('Dengue');

  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [imp, features, quality] = data;
  const F = Object.fromEntries(features.map((f) => [f.key, f]));
  const groupOf = (key) => F[key]?.group;

  const perm = imp.all_permutation_importances.map((f) => ({ key: f.feature, mean: f.importance_mean, sd: f.importance_std }));
  const tree = imp.tree_based_importances.map((f) => ({ key: f.feature, mean: f.importance, sd: 0 }));
  const shownImp = kind === 'perm' ? perm : tree;
  const rank = Object.fromEntries(perm.map((f, i) => [f.key, i + 1]));

  const groupTotals = Object.entries(
    perm.reduce((acc, f) => ({ ...acc, [groupOf(f.key)]: (acc[groupOf(f.key)] || 0) + Math.max(0, f.mean) }), {}),
  ).sort((a, b) => b[1] - a[1]);

  const lookUp = (key) => {
    setQ('');
    setGroup('All');
    setFlash(key);
    requestAnimationFrame(() => document.getElementById(`feat-${key}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }));
  };

  const needle = q.trim().toLowerCase();
  const rows = features.filter(
    (f) => (group === 'All' || f.group === group) && (!needle || f.key.includes(needle) || f.label.toLowerCase().includes(needle)),
  );
  const groups = ['All', ...new Set(features.map((f) => f.group))];
  const coefs = imp.logistic_regression_top_coefficients?.[coefDx] || [];

  return (
    <>
      <p className="sec-no">§{no} Features</p>
      <h1>Which findings the models lean on</h1>
      <p className="standfirst">
        Permutation importance: shuffle one feature across the test records, so it no longer matches its record, and
        see how far macro-F1 falls. Computed for the selected Track {track} model, {modelName(imp.selected_model_id).toLowerCase()}.
      </p>

      <h2>
        Importance <small>Figure 7</small>
      </h2>
      <div className="controls">
        <Choice label="Measure" value={kind} onChange={setKind} options={[['perm', 'Permutation'], ['tree', 'Random-forest impurity']]} />
        <Choice label="Number shown" value={topN} onChange={setTopN} options={[[10, 'Top 10'], [15, 'Top 15'], [100, 'All']]} />
      </div>
      <div className="chart-key">
        {Object.entries(GROUP_COLOUR)
          .filter(([g]) => features.some((f) => f.group === g))
          .map(([g, c]) => (
            <span key={g}>
              <i className="dot" style={{ '--c': c, borderColor: c, borderRadius: 0 }} /> {g}
            </span>
          ))}
      </div>
      <figure>
        <HBars
          rows={shownImp.slice(0, topN).map((f) => ({ key: f.key, label: label(f.key), value: f.mean, sd: f.sd, colour: GROUP_COLOUR[groupOf(f.key)] }))}
          onPick={lookUp}
          tickFmt={(v) => +v.toFixed(3) + ''}
        />
        <figcaption>
          <b>Figure 7.</b>{' '}
          {kind === 'perm'
            ? 'Mean fall in test macro-F1 when the feature is shuffled; whiskers show one standard deviation over repeats.'
            : 'Mean decrease in impurity in a random forest trained on the same data (top 20 only). Impurity importance favours continuous features with many split points.'}{' '}
          Select a bar to look the feature up below.
        </figcaption>
      </figure>
      <Note n="1">
        Importance describes these models on this dataset. A feature can score low because another carries the same
        information (ALT and AST, for instance), not because it is clinically irrelevant.
      </Note>

      <h2>
        By group <small>Figure 8</small>
      </h2>
      <figure>
        <HBars
          rows={groupTotals.map(([g, v]) => ({ key: g, label: g, value: v, colour: GROUP_COLOUR[g] }))}
          labelWidth={190}
          tickFmt={(v) => +v.toFixed(3) + ''}
        />
        <figcaption>
          <b>Figure 8.</b> Sum of the positive permutation importances in each group.
          {track === 'B' && ' On Track B the diagnostic tests dominate, which is the shortcut discussed in §4.'}
        </figcaption>
      </figure>

      {coefs.length > 0 && (
        <>
          <h2>
            Logistic regression, class by class <small>Table 8</small>
          </h2>
          <div className="controls">
            <select aria-label="Class" value={coefDx} onChange={(e) => setCoefDx(e.target.value)}>
              {Object.keys(DX_COLOUR).map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div className="table-scroll" style={{ maxWidth: 520 }}>
            <table>
              <thead>
                <tr>
                  <th>Feature</th>
                  <th className="r">Coefficient</th>
                  <th>Direction</th>
                </tr>
              </thead>
              <tbody>
                {coefs.map((c) => (
                  <tr key={c.feature}>
                    <td>{label(c.feature)}</td>
                    <td className={`r num ${c.coefficient > 0 ? 'up' : 'down'}`}>{c.coefficient.toFixed(2)}</td>
                    <td className="ink2" style={{ fontSize: '0.84rem' }}>
                      {c.coefficient > 0 ? 'more' : 'less'} likely <Dx name={coefDx} full={false} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8, maxWidth: '66ch' }}>
            <b>Table 8.</b> The ten largest coefficients of the logistic-regression model for {short(coefDx)}, on
            standardised inputs: a coefficient of 1 means one standard deviation more of the feature multiplies the odds
            by about 2.7.
          </p>
        </>
      )}

      <h2 style={{ scrollMarginTop: 90 }}>
        Dictionary <small>Table 9</small>
      </h2>
      <div className="controls wide">
        <input type="search" placeholder="Search by name" aria-label="Search features" value={q} onChange={(e) => setQ(e.target.value)} />
        <select aria-label="Group" value={group} onChange={(e) => setGroup(e.target.value)}>
          {groups.map((g) => (
            <option key={g}>{g}</option>
          ))}
        </select>
        <span className="muted" style={{ fontSize: '0.84rem' }}>
          {rows.length} of {features.length}
        </span>
      </div>
      <div className="table-scroll wide">
        <table>
          <thead>
            <tr>
              <th className="r">Rank</th>
              <th>Feature</th>
              <th>Unit</th>
              <th>Valid range</th>
              <th>In the dataset</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((f) => {
              const s = quality.feature_summary?.[f.key];
              const glyph = s && (f.kind === 'num' || f.kind === 'score')
                ? { p05: s.observed_min, p95: s.observed_max, q1: Math.max(s.observed_min, s.mean - s.std), q3: Math.min(s.observed_max, s.mean + s.std), median: s.median }
                : null;
              return (
                <tr key={`${f.key}-${flash === f.key}`} id={`feat-${f.key}`} className={flash === f.key ? 'flash' : ''}>
                  <td className="r num muted">{rank[f.key]}</td>
                  <td>
                    {f.label}
                    <div className="mono muted" style={{ fontSize: '0.72rem' }}>{f.key}</div>
                  </td>
                  <td className="ink2">{f.unit || '–'}</td>
                  <td className="num nowrap ink2">
                    {f.kind === 'bin' ? 'no / yes' : f.kind === 'test' ? 'not done / neg / pos' : `${val(f.min, f)} – ${val(f.max, f)}`}
                  </td>
                  <td style={{ minWidth: 170 }}>
                    {glyph ? (
                      <span style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                        <BoxGlyph s={glyph} lo={f.min} hi={f.max} />
                        <span className="num muted" style={{ fontSize: '0.76rem' }}>{val(s.median, f)}</span>
                      </span>
                    ) : f.kind === 'bin' && s ? (
                      <span className="ink2" style={{ fontSize: '0.82rem' }}>present in {pct(s.mean, 0)}</span>
                    ) : (
                      <span className="ink2" style={{ fontSize: '0.82rem' }}>{f.desc}</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8 }}>
        <b>Table 9.</b> The line spans the lowest to highest value observed, drawn on the valid range; the box covers
        the mean ± one standard deviation; the rust mark is the median (also printed).
      </p>
    </>
  );
}
