import { api } from '../api';
import { useData, Loading, Problem, Note, Dx } from '../components/bits';
import { HBars } from '../components/charts';
import { int, pct } from '../format';
import { go } from '../App';

const STATUS_WORD = { pass: 'Passed', note: 'Note', fail: 'Failed' };

export default function Data({ no }) {
  const { data, error } = useData(() => api.audit(), []);
  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const a = data;
  const blanks = a.features.filter((f) => f.missing > 0).sort((x, y) => y.missing - x.missing);
  const nBlank = blanks.reduce((s, f) => s + f.missing, 0);
  const clinical = a.features.filter((f) => f.kind !== 'test').length;
  const tests = a.features.length - clinical;
  const fails = a.checks.filter((c) => c.status === 'fail').length;

  return (
    <>
      <p className="sec-no">§{no} Data</p>
      <h1>What is in the cohort, and what was checked</h1>
      <p className="standfirst">
        The cohort is produced by <code className="mono">pipeline/simulate.py</code> with a fixed seed, so running it
        again gives exactly the same {int(a.rows)} cases. The checks below run on every regeneration.
      </p>

      <div className="figures">
        <div>
          <strong>{int(a.rows)}</strong>
          <span>cases, {Object.values(a.class_counts)[0]} for each of {a.classes.length} diagnoses</span>
        </div>
        <div>
          <strong>{clinical} + {tests}</strong>
          <span>clinical findings + specific test results</span>
        </div>
        <div>
          <strong>{pct(nBlank / (a.rows * a.features.length), 1)}</strong>
          <span>of cells blank ({int(nBlank)}), all in blood tests that were "not sent"</span>
        </div>
      </div>

      <h2>
        Checks <small>{fails ? `${fails} failed` : 'none failed'}</small>
      </h2>
      <ul className="checklist">
        {a.checks.map((c) => (
          <li key={c.name}>
            <span className={`status ${c.status}`}>{STATUS_WORD[c.status]}</span>
            <div>
              <strong>{c.name}</strong>
              <p>{c.detail}</p>
            </div>
          </li>
        ))}
      </ul>
      <Note n="1">
        <b>Note</b> marks something that is not an error but affects how results should be read.
      </Note>

      <h2>
        Blank results <small>Figure 11</small>
      </h2>
      <figure>
        <HBars rows={blanks.map((f) => ({ key: f.key, label: f.label, value: f.missing, colour: '#a99f8a' }))} fmt={(v) => int(v)} labelWidth={150} />
        <figcaption>
          <b>Figure 11.</b> Cases with no value recorded. Inside every model, blanks are replaced with the median of the
          training cases. The test cases never contribute to that median.
        </figcaption>
      </figure>
      <Note n="2">
        You can leave these results blank on the <button type="button" className="textlink" onClick={() => go('case')}>Try a case</button> page
        too; the model fills them in the same way.
      </Note>

      <h2>Cases per diagnosis</h2>
      <div className="table-scroll" style={{ maxWidth: 560 }}>
        <table>
          <thead>
            <tr>
              <th>Diagnosis</th>
              <th className="r">Cases</th>
              <th className="r">Share</th>
            </tr>
          </thead>
          <tbody>
            {a.classes.map((c) => (
              <tr key={c} className="clickable" onClick={() => go('diagnoses', { dx: c })}>
                <td><Dx name={c} /></td>
                <td className="r num">{a.class_counts[c]}</td>
                <td className="r num">{pct(a.class_counts[c] / a.rows)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="ink2" style={{ fontSize: '0.86rem', marginTop: 10, maxWidth: '64ch' }}>
        Equal class sizes make the task easier to read but less realistic: in practice the mix of diagnoses depends on
        region and season, and a model tuned to equal sizes would over-call the rare ones.
      </p>

      <h2>How cases were made</h2>
      <div className="prose">
        <p>
          Of the {int(a.rows)} cases, {int(a.profile_counts.typical)} follow their diagnosis's profile,{' '}
          {int(a.profile_counts.borrowed)} borrow about half their findings from a clinically similar disease (dengue
          and malaria, tuberculosis and COVID-19, hepatitis B and the non-specific group, among others), and{' '}
          {int(a.profile_counts.atypical)} are atypical, with every finding pulled 60% of the way toward the cohort
          average.
        </p>
        <p>
          Each specific test is "not done" for 15% of cases with that disease and 35% of the rest. When done, it is
          positive in 88% of true cases and 2% of others.
        </p>
      </div>
    </>
  );
}
