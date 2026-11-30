import { useRef, useState } from 'react';
import { api } from '../api';
import { useData, Loading, Problem, Note, Choice } from '../components/bits';
import { HBars, BoxGlyph } from '../components/charts';
import { pct, val } from '../format';

// Lighter tints of the group colours (each blended ~45% toward the page colour).
const GROUP_COLOUR = {
  History: '#b599a9',
  Symptoms: '#e0c486',
  Examination: '#93aab8',
  'Blood tests': '#89b4ae',
  'Specific tests': '#d49d83',
};

export default function Features({ track, no }) {
  const { data, error } = useData(() => Promise.all([api.importance(track), api.audit(), api.models(track)]), [track]);
  const [topN, setTopN] = useState(15);
  const [q, setQ] = useState('');
  const [group, setGroup] = useState('All');
  const [flash, setFlash] = useState(null);
  const dict = useRef(null);

  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [imp, audit, models] = data;
  const modelName = models.models.find((m) => m.id === imp.model).name;
  const used = new Set(models.features);
  const stats = audit.features.filter((f) => used.has(f.key));
  const groups = ['All', ...new Set(stats.map((f) => f.group))];
  const rank = Object.fromEntries(imp.features.map((f, i) => [f.key, i + 1]));

  const lookUp = (key) => {
    setQ('');
    setGroup('All');
    setFlash(key);
    requestAnimationFrame(() => {
      document.getElementById(`feat-${key}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  };

  const needle = q.trim().toLowerCase();
  const rows = stats.filter(
    (f) => (group === 'All' || f.group === group) && (!needle || f.key.includes(needle) || f.label.toLowerCase().includes(needle)),
  );

  return (
    <>
      <p className="sec-no">§{no} Features</p>
      <h1>Which findings the model leans on</h1>
      <p className="standfirst">
        Permutation importance: shuffle one feature across the test cases, so it no longer matches its case, and see
        how far macro-F1 falls. Repeated {imp.repeats} times for the selected Track {track} model, {modelName.toLowerCase()}.
      </p>

      <h2>
        Importance <small>Figure 8</small>
      </h2>
      <div className="controls">
        <Choice label="Number shown" value={topN} onChange={setTopN} options={[[10, 'Top 10'], [15, 'Top 15'], [imp.features.length, `All ${imp.features.length}`]]} />
      </div>
      <div className="chart-key">
        {Object.entries(GROUP_COLOUR)
          .filter(([g]) => imp.features.some((f) => f.group === g))
          .map(([g, c]) => (
            <span key={g}>
              <i className="dot" style={{ '--c': c, borderColor: c, borderRadius: 0 }} /> {g}
            </span>
          ))}
      </div>
      <figure>
        <HBars
          rows={imp.features.slice(0, topN).map((f) => ({ key: f.key, label: f.label, value: f.mean, sd: f.sd, colour: GROUP_COLOUR[f.group] }))}
          onPick={lookUp}
          tickFmt={(v) => +v.toFixed(3) + ''}
        />
        <figcaption>
          <b>Figure 8.</b> Mean fall in test macro-F1 when the feature is shuffled; whiskers show one standard
          deviation over {imp.repeats} shuffles. Select a bar to look the feature up below.
        </figcaption>
      </figure>
      <Note n="1">
        Importance is about this model and these simulated data. A feature can score low because another one carries
        the same information (ALT and bilirubin, for instance), not because it is clinically irrelevant.
      </Note>

      <h2>
        By group <small>Figure 9</small>
      </h2>
      <figure>
        <HBars rows={imp.groups.map((g) => ({ key: g.group, label: g.group, value: g.total, colour: GROUP_COLOUR[g.group] }))} labelWidth={130} tickFmt={(v) => +v.toFixed(3) + ''} />
        <figcaption>
          <b>Figure 9.</b> Sum of the positive importances in each group.
          {track === 'B' && ' On Track B the specific tests dominate, which is the shortcut discussed in §4.'}
        </figcaption>
      </figure>

      <h2 ref={dict} style={{ scrollMarginTop: 90 }}>
        Dictionary <small>Table 7</small>
      </h2>
      <div className="controls wide">
        <input type="search" placeholder="Search by name" aria-label="Search features" value={q} onChange={(e) => setQ(e.target.value)} />
        <select aria-label="Group" value={group} onChange={(e) => setGroup(e.target.value)}>
          {groups.map((g) => (
            <option key={g}>{g}</option>
          ))}
        </select>
        <span className="muted" style={{ fontSize: '0.84rem' }}>
          {rows.length} of {stats.length}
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
              <th>Spread in the cohort</th>
              <th className="r">Blank</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((f) => (
              <tr key={`${f.key}-${flash === f.key}`} id={`feat-${f.key}`} className={flash === f.key ? 'flash' : ''}>
                <td className="r num muted">{rank[f.key]}</td>
                <td>
                  {f.label}
                  <div className="mono muted" style={{ fontSize: '0.72rem' }}>{f.key}</div>
                </td>
                <td className="ink2">{f.unit || '–'}</td>
                <td className="num nowrap ink2">
                  {f.kind === 'bin' ? 'no / yes' : f.kind === 'test' ? 'not done / neg / pos' : f.kind === 'ord' ? '0–3' : `${f.min} – ${f.max}`}
                </td>
                <td style={{ minWidth: 160 }}>
                  {f.kind === 'num' || f.kind === 'ord' ? (
                    <span style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                      <BoxGlyph s={f} lo={f.p05 - (f.p95 - f.p05) * 0.05} hi={f.p95 + (f.p95 - f.p05) * 0.05} />
                      <span className="num muted" style={{ fontSize: '0.76rem' }}>
                        {val(f.median, { step: f.median % 1 ? 0.1 : 1 })}
                      </span>
                    </span>
                  ) : f.kind === 'bin' ? (
                    <span className="ink2" style={{ fontSize: '0.82rem' }}>present in {pct(f.present, 0)}</span>
                  ) : (
                    <span className="ink2" style={{ fontSize: '0.82rem' }}>
                      {pct(f.positive, 0)} positive · {pct(f.not_done, 0)} not done
                    </span>
                  )}
                </td>
                <td className={`r num ${f.missing ? '' : 'muted'}`}>{f.missing || '–'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8 }}>
        <b>Table 7.</b> Spread: the line runs from the 5th to the 95th percentile, the box covers the middle half,
        the rust mark is the median (also printed).
      </p>
    </>
  );
}
