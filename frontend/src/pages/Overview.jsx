import { api } from '../api';
import { PROJECT, DX_COLOUR, TRACK_LABEL, label } from '../content';
import { useData, Loading, Problem, Note, Dx } from '../components/bits';
import { TrackDots, HBars } from '../components/charts';
import { pct, dec, list, int } from '../format';
import { go } from '../App';

export default function Overview({ no }) {
  const { data, error } = useData(
    () => Promise.all([api.overview(), api.models('A'), api.models('B'), api.distribution(), api.importance('A')]),
    [],
  );
  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [ov, A, B, dist, impA] = data;
  const a = A.models.find((m) => m.selected);
  const b = B.models.find((m) => m.selected);
  const gap = b.test.macro_f1 - a.test.macro_f1;
  const nTrain = ov.dataset_records - A.n_test;
  const perClass = dist[0]?.record_count;

  const ranked = A.models.filter((m) => m.id !== 'dummy').sort((x, y) => y.cv_mean - x.cv_mean);
  const spread = ranked[0].cv_mean - ranked[2].cv_mean;
  const dotRows = [...A.models]
    .sort((x, y) => y.cv_mean - x.cv_mean)
    .map((m) => {
      const mb = B.models.find((x) => x.id === m.id);
      return { label: m.name, a: { mean: m.cv_mean, sd: m.cv_sd }, b: { mean: mb.cv_mean, sd: mb.cv_sd } };
    });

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
          Dengue, malaria, typhoid fever, tuberculosis, COVID-19 and hepatitis B can look alike when a patient first
          presents, particularly in the first days of fever. This project asks how well standard classifiers separate
          them using information that is routinely available before any disease-specific test. The dataset holds{' '}
          {int(ov.dataset_records)} records ({perClass} per class, including a reference class with no target pattern)
          with deliberate overlap between related diseases.
        </p>
        <p>
          Six classifiers were cross-validated on {int(nTrain)} records and tested once on {int(A.n_test)}. With{' '}
          {A.features.length} symptom, vital-sign and routine laboratory features (Track A), the selected model,{' '}
          {a.name.toLowerCase()}, reached a test macro-F1 of {dec(a.test.macro_f1)}. Adding{' '}
          {B.features.length - A.features.length} disease-specific test results (Track B) raised this to{' '}
          {dec(b.test.macro_f1)}. Because the test fields are derived from the true class, most of that gain is a
          shortcut; Track A is the benchmark that answers the question.
        </p>
      </div>

      <div className="figures">
        <div>
          <strong>{dec(a.test.macro_f1, 2)}</strong>
          <span>macro-F1 from symptoms and routine labs (Track A, test set)</span>
        </div>
        <div>
          <strong>{dec(b.test.macro_f1, 2)}</strong>
          <span>with diagnostic test results added (Track B)</span>
        </div>
        <div>
          <strong>{(gap * 100).toFixed(1)}</strong>
          <span>percentage points gained from the test results</span>
        </div>
      </div>
      <Note n="1">
        Macro-F1 averages the F1 score of the seven classes equally, so a model cannot score well by being good at
        only the easy ones.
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
          two feature sets for the same model.{' '}
          <button type="button" className="textlink" onClick={() => go('models')}>More in §3.</button>
        </figcaption>
      </figure>
      {spread < 0.01 && (
        <Note n="2">
          On Track A the three best models ({list(ranked.slice(0, 3).map((m) => m.name.toLowerCase()))}) are within{' '}
          <b>{(spread * 100).toFixed(2)} points</b> of each other in cross-validation. Which one is "selected" is close
          to a coin toss.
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
                  <b>{t}</b> · {TRACK_LABEL[t].long} <span className="muted">({T.features.length})</span>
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
        What the Track A model relies on <small>Figure 2</small>
      </h2>
      <figure>
        <HBars
          rows={impA.all_permutation_importances.slice(0, 6).map((f) => ({ key: f.feature, label: label(f.feature), value: f.importance_mean, sd: f.importance_std, colour: '#89b4ae' }))}
          tickFmt={(v) => +v.toFixed(3) + ''}
          onPick={() => go('features')}
        />
        <figcaption>
          <b>Figure 2.</b> The six most important features for {modelName(impA)} on Track A: the fall in test macro-F1
          when each one is shuffled. <button type="button" className="textlink" onClick={() => go('features')}>All features in §5.</button>
        </figcaption>
      </figure>

      <p style={{ marginTop: 28, fontSize: '0.9rem' }}>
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

function modelName(imp) {
  return (imp.selected_model_name || 'the selected model').toLowerCase().replace('hist gradient boosting', 'gradient boosting');
}
