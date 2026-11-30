import { useState } from 'react';
import { PROJECT, TRACK_LABEL } from '../content';
import { Note, Choice } from '../components/bits';

const STEPS = [
  ['Dataset', 'scripts/generate_dataset.py writes the feature dictionary and quality report; scripts/create_realistic_dataset.py then produces the final dataset, in which about 14% of records take the profile of a related disease and 18% are atypical.'],
  ['Quality checks', 'Missing values, duplicates, non-finite values, ranges and class balance are recorded in reports/dataset_quality.json.'],
  ['Split', 'Stratified 80/20 train/test split with a fixed seed. Scaling is fitted inside each model pipeline, on training data only.'],
  ['Training', 'Six classifiers from scikit-learn: stratified baseline, logistic regression, decision tree, random forest, extra trees and histogram gradient boosting (scripts/train_compare.py).'],
  ['Selection', 'The model with the highest mean macro-F1 over 5-fold stratified cross-validation on the training set is selected for each track.'],
  ['Evaluation', 'Every model is scored once on the held-out test set: accuracy, balanced accuracy, macro and weighted F1, ROC-AUC, log loss, per-class scores and confusion matrix.'],
  ['Interpretation', 'Permutation importance, random-forest impurity importance, logistic-regression coefficients and an analysis of misclassified records (scripts/analyze_features.py).'],
];

function splitName(n) {
  const parts = n.split(' ');
  const last = parts.pop();
  return [last, parts];
}

function apa() {
  const names = PROJECT.authors.map((n) => {
    const [last, first] = splitName(n);
    return `${last}, ${first.map((p) => `${p[0]}.`).join(' ')}`;
  });
  const who = names.length > 1 ? `${names.slice(0, -1).join(', ')}, & ${names.at(-1)}` : names[0];
  return `${who} (${PROJECT.year}). ${PROJECT.name}: ${PROJECT.title} [${PROJECT.programme} project]. ${PROJECT.department}, ${PROJECT.institution}.${PROJECT.repository ? ` ${PROJECT.repository}` : ''}`;
}

function bibtex() {
  const authors = PROJECT.authors.map((n) => {
    const [last, first] = splitName(n);
    return `${last}, ${first.join(' ')}`;
  });
  const lines = [
    `@misc{medilensai${PROJECT.year},`,
    `  title        = {{${PROJECT.name}}: ${PROJECT.title}},`,
    `  author       = {${authors.join(' and ')}},`,
    `  year         = {${PROJECT.year}},`,
    `  howpublished = {${PROJECT.programme}, ${PROJECT.institution}},`,
  ];
  if (PROJECT.repository) lines.push(`  url          = {${PROJECT.repository}},`);
  lines.push('  note         = {Not for clinical use}', '}');
  return lines.join('\n');
}

function Copy({ text }) {
  const [done, setDone] = useState('');
  return (
    <button
      type="button"
      className="btn"
      onClick={() =>
        navigator.clipboard
          .writeText(text)
          .then(() => setDone('Copied'))
          .catch(() => setDone('Copy failed – select the text instead'))
          .finally(() => setTimeout(() => setDone(''), 2000))
      }
    >
      {done || 'Copy'}
    </button>
  );
}

export default function Method({ no }) {
  const [fmt, setFmt] = useState('apa');
  const cite = fmt === 'apa' ? apa() : bibtex();

  return (
    <>
      <p className="sec-no">§{no} Method</p>
      <h1>How the study was run</h1>
      <p className="standfirst">
        Each step is a script in <code className="mono">scripts/</code>. The website reads every result from the
        backend, which serves the files those scripts write to <code className="mono">reports/</code> and{' '}
        <code className="mono">models/</code>.
      </p>

      <h2>Pipeline</h2>
      <ol className="steps">
        {STEPS.map(([t, d]) => (
          <li key={t}>
            <strong>{t}</strong>
            <span>{d}</span>
          </li>
        ))}
      </ol>

      <h2>Two feature sets</h2>
      <div className="two">
        <div className="prose">
          <h3 style={{ marginTop: 0 }}>Track A · {TRACK_LABEL.A.long} (33 features)</h3>
          <p>
            Demographics, exposure history, symptoms, vital signs, full blood count, CRP, procalcitonin and liver
            biochemistry. Disease-specific test results are excluded. This is the main benchmark.
          </p>
        </div>
        <div className="prose">
          <h3 style={{ marginTop: 0 }}>Track B · {TRACK_LABEL.B.long} (40 features)</h3>
          <p>
            Adds seven tests (dengue NS1, malaria RDT, typhoid culture, TB molecular test, COVID-19 PCR, HBsAg and
            anti-HBc IgM), coded not performed (−1), negative (0) or positive (1). Because these are generated from the
            true class, the gap between the tracks measures that shortcut.
          </p>
        </div>
      </div>

      <h2>Limitations</h2>
      <div className="prose">
        <ul>
          <li><b>The class distributions are written from textbook descriptions.</b> The models learn those assumptions, so scores say little about real patients.</li>
          <li><b>Balanced classes.</b> Real case mixes are uneven and change with region and season.</li>
          <li><b>One label per record.</b> Co-infection and conditions outside the seven classes are not represented.</li>
          <li><b>Data inconsistency.</b> Some records have a fever longer than the symptom duration (see §7).</li>
          <li><b>Importance is not causation.</b> It describes these models on this dataset.</li>
          <li><b>The reference class</b> is a modelling device; it does not mean a person is well.</li>
        </ul>
      </div>
      <Note>
        Clinical use of a model like this would need ethics approval, validation on real patient data, calibration
        for the target population and oversight by qualified clinicians.
      </Note>

      <h2>Team</h2>
      <p className="team">
        {PROJECT.authors.map((a) => (
          <span key={a}>{a}</span>
        ))}
      </p>
      <p className="ink2" style={{ fontSize: '0.9rem', marginTop: 6 }}>
        {PROJECT.department}, {PROJECT.institution}. {PROJECT.programme}, {PROJECT.year}.
        {PROJECT.supervisor && <> Supervised by {PROJECT.supervisor}.</>}
      </p>

      <h2>Citing this work</h2>
      <div className="controls">
        <Choice label="Citation format" value={fmt} onChange={setFmt} options={[['apa', 'APA'], ['bib', 'BibTeX']]} />
        <Copy text={cite} />
      </div>
      {fmt === 'apa' ? <p className="cite">{cite}</p> : <pre className="cite">{cite}</pre>}

      <h2>Reproducing the results</h2>
      <pre className="cmd">{`python scripts/generate_dataset.py
python scripts/create_realistic_dataset.py
python scripts/train_compare.py
python scripts/analyze_features.py
python -m pytest tests backend/tests`}</pre>
      <p className="ink2" style={{ fontSize: '0.86rem', marginTop: 8 }}>
        Full set-up instructions are in the README.
      </p>
    </>
  );
}
