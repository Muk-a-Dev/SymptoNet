import { useState } from 'react';
import { api } from '../api';
import { MODEL_NOTES, TRACK_LABEL } from '../content';
import { useData, useSort, Loading, Problem, Note, Choice } from '../components/bits';
import { FoldPlot, HBars } from '../components/charts';
import { dec, pct, list } from '../format';
import { go } from '../App';

const METRICS = [
  ['macro_f1', 'Macro-F1', true],
  ['accuracy', 'Accuracy', true],
  ['balanced_accuracy', 'Balanced accuracy', true],
  ['weighted_f1', 'Weighted F1', true],
  ['roc_auc', 'ROC-AUC', true],
  ['log_loss', 'Log loss', false],
];

export default function Models({ track, no }) {
  const { data, error } = useData(() => Promise.all([api.models(track), api.overview()]), [track]);
  const [metric, setMetric] = useState('macro_f1');
  const [hideBaseline, setHideBaseline] = useState(true);
  const [rows, head] = useSort(data ? data[0].models : [], 'cv_mean', false);

  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [d, ov] = data;
  const nTrain = ov.dataset_records - d.n_test;

  const sel = d.models.find((m) => m.selected);
  const shown = d.models.filter((m) => !(hideBaseline && m.id === 'dummy'));
  const ranked = d.models.filter((m) => m.id !== 'dummy').sort((a, b) => b.cv_mean - a.cv_mean);
  const close = ranked.filter((m) => ranked[0].cv_mean - m.cv_mean < 0.01);
  const lo = Math.min(...shown.flatMap((m) => [m.cv_mean - m.cv_sd, m.test.macro_f1]));
  const domain = [Math.max(0, Math.floor((lo - 0.02) * 20) / 20), 1];

  const [mKey, mLabel, higher] = METRICS.find((m) => m[0] === metric);
  const metricRows = [...shown]
    .sort((a, b) => (higher ? b.test[mKey] - a.test[mKey] : a.test[mKey] - b.test[mKey]))
    .map((m) => ({ key: m.id, label: m.name, value: m.test[mKey], colour: m.selected ? '#b4532a' : '#1e2230' }));

  return (
    <>
      <p className="sec-no">§{no} Models</p>
      <h1>Six classifiers, one split</h1>
      <p className="standfirst">
        Every model was trained on the same {nTrain.toLocaleString('en-GB')} records and cross-validated in five
        folds. The model with the best mean cross-validated macro-F1 was selected, then all six were scored once on
        the {d.n_test.toLocaleString('en-GB')} held-out records. Showing Track {track}: {TRACK_LABEL[track].long.toLowerCase()}.
      </p>

      <h2>
        Cross-validation and test <small>Figure 4</small>
      </h2>
      <div className="controls">
        <label className="tick" style={{ fontSize: '0.86rem' }}>
          <input type="checkbox" checked={hideBaseline} onChange={(e) => setHideBaseline(e.target.checked)} />
          Hide the stratified baseline
        </label>
      </div>
      <div className="chart-key">
        <span><i style={{ width: 3, height: 14, borderTop: 0, borderLeft: '3px solid #1e2230' }} /> CV mean, whiskers ± 1 SD</span>
        <span><i style={{ width: 10, height: 10, border: '1.5px solid #b4532a', transform: 'rotate(45deg)' }} /> test score (filled = selected)</span>
      </div>
      <figure>
        <FoldPlot
          rows={[...shown].sort((a, b) => b.cv_mean - a.cv_mean).map((m) => ({ id: m.id, label: m.name, mean: m.cv_mean, sd: m.cv_sd, test: m.test.macro_f1, selected: m.selected }))}
          domain={domain}
          onPick={(id) => go('evaluation', { model: id })}
        />
        <figcaption>
          <b>Figure 4.</b> Mean macro-F1 over five cross-validation folds (± one standard deviation) and the single
          test-set score. Select a row to open that model in §4.
        </figcaption>
      </figure>
      {close.length > 1 && (
        <Note n="1">
          <b>{list(close.map((m) => m.name.toLowerCase()))}</b> are within one point of each other in cross-validation,
          inside each other's spread. The selection rule picks {sel.name.toLowerCase()}, but the data do not separate them.
        </Note>
      )}

      <h2>
        On the test set <small>Figure 5</small>
      </h2>
      <div className="controls">
        <Choice label="Metric" value={metric} onChange={setMetric} options={METRICS.map(([k, l]) => [k, l])} />
      </div>
      <figure>
        <HBars
          rows={metricRows}
          fmt={(v) => (mKey === 'log_loss' ? v.toFixed(2) : v.toFixed(3))}
          tickFmt={(v) => +v.toFixed(2) + ''}
          max={higher ? 1 : undefined}
        />
        <figcaption>
          <b>Figure 5.</b> {mLabel} on the held-out test set, {higher ? 'higher' : 'lower'} is better. The selected model
          is in rust.
          {mKey === 'log_loss' && ' Log loss punishes confident mistakes heavily; the baseline is off the scale when shown.'}
        </figcaption>
      </figure>

      <h2>
        Full results <small>Table 3</small>
      </h2>
      <div className="table-scroll wide">
        <table>
          <thead>
            <tr>
              {head('name', 'Model', { asc: true })}
              {head('cv_mean', 'CV macro-F1', { cls: 'r' })}
              {head('f1', 'Test macro-F1', { cls: 'r', get: (m) => m.test.macro_f1 })}
              {head('acc', 'Accuracy', { cls: 'r', get: (m) => m.test.accuracy })}
              {head('bacc', 'Bal. acc.', { cls: 'r', get: (m) => m.test.balanced_accuracy })}
              {head('auc', 'ROC-AUC', { cls: 'r', get: (m) => m.test.roc_auc })}
              {head('ll', 'Log loss', { cls: 'r', get: (m) => m.test.log_loss, asc: true })}
              {head('seconds', 'Train (s)', { cls: 'r', asc: true })}
              {head('latency_ms', 'Predict (ms)', { cls: 'r', asc: true })}
            </tr>
          </thead>
          <tbody>
            {rows.map((m) => (
              <tr key={m.id} className={`clickable ${m.selected ? 'is-picked' : ''}`} onClick={() => go('evaluation', { model: m.id })} title={MODEL_NOTES[m.id]}>
                <td className="nowrap">
                  {m.name}
                  {m.selected && <span className="muted"> · selected</span>}
                </td>
                <td className="r num nowrap">
                  {dec(m.cv_mean)} <span className="muted">± {dec(m.cv_sd)}</span>
                </td>
                <td className="r num">{dec(m.test.macro_f1)}</td>
                <td className="r num">{pct(m.test.accuracy)}</td>
                <td className="r num">{pct(m.test.balanced_accuracy)}</td>
                <td className="r num">{dec(m.test.roc_auc)}</td>
                <td className="r num">{m.test.log_loss.toFixed(2)}</td>
                <td className="r num">{m.seconds.toFixed(2)}</td>
                <td className="r num">{m.latency_ms.toFixed(3)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8 }}>
        <b>Table 3.</b> CV is mean ± SD over five folds of the training set; every other column is the test set.
        Predict is the time per record.
      </p>

      <h2>What each model is</h2>
      <dl className="prose" style={{ display: 'grid', gridTemplateColumns: 'max-content 1fr', gap: '6px 18px', fontSize: '0.92rem' }}>
        {d.models.map((m) => (
          <div key={m.id} style={{ display: 'contents' }}>
            <dt style={{ fontWeight: 700 }}>{m.name}</dt>
            <dd className="ink2">{MODEL_NOTES[m.id]}</dd>
          </div>
        ))}
      </dl>
    </>
  );
}
