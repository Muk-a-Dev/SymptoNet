import { api } from '../api';
import { useData, Loading, Problem, Note, Dx } from '../components/bits';
import { int, pct, val } from '../format';
import { go } from '../App';
import PROFILES from '../data/classProfiles.json';

const STATUS_WORD = { pass: 'Passed', note: 'Note', fail: 'Failed' };

export default function Data({ no }) {
  const { data, error } = useData(() => Promise.all([api.quality(), api.features('B')]), []);
  if (error) return <Problem error={error} />;
  if (!data) return <Loading />;
  const [q, features] = data;

  const outOfRange = features.filter((f) => {
    const s = q.feature_summary[f.key];
    return s && (s.observed_min < f.min || s.observed_max > f.max);
  });
  const counts = Object.values(q.class_counts);
  const ratio = Math.max(...counts) / Math.min(...counts);
  const nTests = features.filter((f) => f.kind === 'test').length;
  const fever = PROFILES.fever_longer_than_symptoms;

  const checks = [
    { name: 'Missing values', status: q.missing_values ? 'fail' : 'pass', detail: q.missing_values ? `${int(q.missing_values)} blank cells.` : 'No blank cells.' },
    { name: 'Duplicate records', status: q.duplicate_records ? 'fail' : 'pass', detail: q.duplicate_records ? `${q.duplicate_records} duplicated records.` : 'No two records are identical.' },
    { name: 'Non-finite values', status: q.infinite_values ? 'fail' : 'pass', detail: q.infinite_values ? `${q.infinite_values} infinite values.` : 'No infinite values.' },
    {
      name: 'Values within valid range',
      status: outOfRange.length ? 'fail' : 'pass',
      detail: outOfRange.length ? `Outside the dictionary range: ${outOfRange.map((f) => f.label).join(', ')}.` : 'Every observed value lies inside the range in the feature dictionary.',
    },
    {
      name: 'Class balance',
      status: ratio < 1.5 ? 'pass' : 'note',
      detail: `${Math.min(...counts)}–${Math.max(...counts)} records per class (ratio ${ratio.toFixed(2)}). Real case mixes are far less balanced.`,
    },
    {
      name: 'Fever no longer than symptoms',
      status: fever ? 'note' : 'pass',
      detail: fever
        ? `${int(fever)} records have a fever duration longer than the symptom duration. The API rejects such inputs, but these records remain in the training data.`
        : 'Fever duration never exceeds symptom duration.',
    },
  ];

  return (
    <>
      <p className="sec-no">§{no} Data</p>
      <h1>What is in the dataset, and what was checked</h1>
      <p className="standfirst">
        <code className="mono">{q.dataset_name || 'communicable_disease_dataset.csv'}</code>, generated with random seed{' '}
        {q.random_seed}. The checks below are read from <code className="mono">reports/dataset_quality.json</code> and
        the feature dictionary.
      </p>

      <div className="figures">
        <div>
          <strong>{int(q.total_records)}</strong>
          <span>records, {Math.min(...counts)} for each of {q.num_classes} classes</span>
        </div>
        <div>
          <strong>{q.total_features - nTests} + {nTests}</strong>
          <span>clinical features + diagnostic test results</span>
        </div>
        <div>
          <strong>{int(q.missing_values)}</strong>
          <span>missing values</span>
        </div>
      </div>

      <h2>
        Checks <small>{checks.some((c) => c.status === 'fail') ? 'some failed' : 'none failed'}</small>
      </h2>
      <ul className="checklist">
        {checks.map((c) => (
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

      <h2>Records per class</h2>
      <div className="table-scroll" style={{ maxWidth: 560 }}>
        <table>
          <thead>
            <tr>
              <th>Class</th>
              <th className="r">Records</th>
              <th className="r">Share</th>
            </tr>
          </thead>
          <tbody>
            {q.classes.map((c) => (
              <tr key={c} className="clickable" onClick={() => go('diagnoses', { dx: c })}>
                <td><Dx name={c} /></td>
                <td className="r num">{q.class_counts[c]}</td>
                <td className="r num">{pct(q.class_counts[c] / q.total_records)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>
        Feature summary <small>Table 10</small>
      </h2>
      <div className="table-scroll wide">
        <table>
          <thead>
            <tr>
              <th>Feature</th>
              <th>Group</th>
              <th className="r">Min</th>
              <th className="r">Median</th>
              <th className="r">Mean</th>
              <th className="r">SD</th>
              <th className="r">Max</th>
            </tr>
          </thead>
          <tbody>
            {features.filter((f) => f.kind !== 'test').map((f) => {
              const s = q.feature_summary[f.key];
              const fmt = (v) => (f.kind === 'bin' ? v.toFixed(2) : val(v, { step: f.step < 1 ? f.step : 0.1 }));
              return (
                <tr key={f.key}>
                  <td>{f.label} {f.unit && f.kind !== 'bin' && <span className="muted">({f.unit})</span>}</td>
                  <td className="ink2" style={{ fontSize: '0.82rem' }}>{f.group}</td>
                  <td className="r num">{fmt(s.observed_min)}</td>
                  <td className="r num">{fmt(s.median)}</td>
                  <td className="r num">{fmt(s.mean)}</td>
                  <td className="r num muted">{fmt(s.std)}</td>
                  <td className="r num">{fmt(s.observed_max)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="ink2" style={{ fontSize: '0.82rem', marginTop: 8 }}>
        <b>Table 10.</b> For yes/no features the mean is the share of records with the finding.
      </p>
    </>
  );
}
