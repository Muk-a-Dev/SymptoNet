import { api } from '../api';
import { PROJECT, DX_COLOUR, TRACK_LABEL } from '../content';
import { useData, Loading, Problem, Note, Dx } from '../components/bits';
import { TrackDots, StackBars } from '../components/charts';
import { pct, dec, list, int } from '../format';
import { go } from '../App';

const PROFILE_COLOURS = { typical: '#1e2230', borrowed: '#b4532a', atypical: '#c9bfa8' };

export default function Overview({ no }) {
  const { data, error } = useData(() => Promise.all([api.summary(), api.classes()]), []);
  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [s, cls] = data;
  const A = s.tracks.A;
  const B = s.tracks.B;
  const sel = (t) => t.models.find((m) => m.selected);
  const a = sel(A);
  const b = sel(B);
  const gap = b.test.macro_f1 - a.test.macro_f1;

  const ranked = [...A.models].filter((m) => m.id !== 'baseline').sort((x, y) => y.cv_mean - x.cv_mean);
  const spread = ranked[0].cv_mean - ranked[2].cv_mean;
  const dotRows = [...A.models]
    .sort((x, y) => y.cv_mean - x.cv_mean)
    .map((m) => {
      const mb = B.models.find((x) => x.id === m.id);
      return { label: m.name, a: { mean: m.cv_mean, sd: m.cv_sd }, b: { mean: mb.cv_mean, sd: mb.cv_sd } };
    });

  const nPer = Object.values(s.class_counts)[0];
  const borrowed = s.profile_counts.borrowed / s.rows;
  const atypical = s.profile_counts.atypical / s.rows;

  return (
    <>
      <p className="sec-no">§{no} Overview</p>
      <h1>{PROJECT.title}</h1>
      <p className="authors">{list(PROJECT.authors)}</p>
      <p className="affil">
        {PROJECT.department}, {PROJECT.institution} · {PROJECT.programme}, {PROJECT.year}
        {PROJECT.supervisor && <> · Supervised by {PROJECT.supervisor}</>}
      </p>

      <div className="abstract">
        <span className="abstract-label">Abstract</span>
        <p>
          Dengue, malaria, typhoid fever, tuberculosis, COVID-19 and hepatitis B often look alike when a patient first
          comes in with a fever. We asked how far standard classifiers can separate them using only what is recorded at
          the bedside: the history, symptoms, examination and routine blood tests. With no suitable patient data
          available, we simulated a cohort of {int(s.rows)} cases ({nPer} per diagnosis, including a non-specific
          reference group). To keep the task honest, {pct(borrowed, 0)} of cases borrow findings from a related
          disease, {pct(atypical, 0)} are atypical, and some blood results are missing.
        </p>
        <p>
          Six classifiers were cross-validated on {int(A.n_train)} cases and tested once on {int(A.n_test)}. From
          clinical findings alone ({A.n_features} variables) the selected model, {a.name.toLowerCase()}, reached a test
          macro-F1 of {dec(a.test.macro_f1)}. Adding seven disease-specific test results raised this to{' '}
          {dec(b.test.macro_f1)}. Because those results are simulated from the true diagnosis, most of that gain is a
          shortcut; the clinical-only figure is the one that answers our question.
        </p>
      </div>

      <div className="figures">
        <div>
          <strong>{dec(a.test.macro_f1, 2)}</strong>
          <span>macro-F1 from clinical findings only (Track A, test set)</span>
        </div>
        <div>
          <strong>{dec(b.test.macro_f1, 2)}</strong>
          <span>with specific test results added (Track B)</span>
        </div>
        <div>
          <strong>{(gap * 100).toFixed(1)}</strong>
          <span>percentage points gained from the test results</span>
        </div>
      </div>
      <Note n="1">
        Macro-F1 averages the F1 score of the seven diagnoses equally, so a model cannot score well by being good at
        only the common or easy ones.
      </Note>

      <h2>
        Six models, two feature sets <small>Figure 1</small>
      </h2>
      <div className="chart-key">
        <span><i className="dot" style={{ '--c': '#1e2230' }} /> Track A · {TRACK_LABEL.A.long.toLowerCase()}</span>
        <span><i className="dot" style={{ '--c': '#fbf8f1' }} /> Track B · {TRACK_LABEL.B.long.toLowerCase()}</span>
      </div>
      <figure>
        <TrackDots rows={dotRows} domain={[0, 1]} />
        <figcaption>
          <b>Figure 1.</b> Cross-validated macro-F1 (mean ± SD over five folds) for each model. The grey band joins the
          two feature sets for the same model. <button type="button" className="textlink" onClick={() => go('models')}>See every fold in §3.</button>
        </figcaption>
      </figure>
      {spread < 0.01 && (
        <Note n="2">
          On Track A the three best models ({list(ranked.slice(0, 3).map((m) => m.name.toLowerCase()))}) are within{' '}
          <b>{(spread * 100).toFixed(1)} points</b> of each other. Which one is "selected" is close to a coin toss.
        </Note>
      )}

      <h2>
        Selected models <small>Table 1</small>
      </h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Feature set</th>
              <th>Model</th>
              <th className="r">CV macro-F1</th>
              <th className="r">Test macro-F1</th>
              <th className="r">Accuracy</th>
              <th className="r">ROC-AUC</th>
            </tr>
          </thead>
          <tbody>
            {[['A', A, a], ['B', B, b]].map(([t, T, m]) => (
              <tr key={t} className="clickable" onClick={() => go('evaluation', { track: t })} title="Open in §4">
                <td>
                  <b>{t}</b> · {TRACK_LABEL[t].long} <span className="muted">({T.n_features})</span>
                </td>
                <td>{m.name}</td>
                <td className="r num nowrap">
                  {dec(m.cv_mean)} <span className="muted">± {dec(m.cv_sd)}</span>
                </td>
                <td className="r num">{dec(m.test.macro_f1)}</td>
                <td className="r num">{pct(m.test.accuracy)}</td>
                <td className="r num">{dec(m.test.roc_auc)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>
        The cohort <small>Figure 2</small>
      </h2>
      <figure>
        <StackBars
          rows={cls.classes.map((c) => ({ label: c.name, ...c.profiles }))}
          parts={['typical', 'borrowed', 'atypical']}
          colours={PROFILE_COLOURS}
          fmt={(v) => `${v} cases`}
        />
        <figcaption>
          <b>Figure 2.</b> Cases per diagnosis by how they were simulated. <i>Borrowed</i> cases take about half their
          findings from a similar disease; <i>atypical</i> cases have every finding pulled toward the cohort average.
        </figcaption>
      </figure>
      <Note n="3">
        Most informative findings on Track A:{' '}
        {A.top_features.map((f, i) => (
          <span key={f.key}>
            {i ? ', ' : ''}
            {/^[A-Z]{2,}/.test(f.label) ? f.label : f.label.toLowerCase()}
          </span>
        ))}
        . <button type="button" className="textlink" onClick={() => go('features')}>§5</button>
      </Note>
      <p style={{ marginTop: 18, fontSize: '0.9rem' }}>
        {Object.keys(DX_COLOUR).map((c, i) => (
          <span key={c}>
            {i ? ' · ' : ''}
            <a href={`#/diagnoses?dx=${encodeURIComponent(c)}`} style={{ textDecoration: 'none', color: 'inherit' }}>
              <Dx name={c} />
            </a>
          </span>
        ))}
      </p>
    </>
  );
}
