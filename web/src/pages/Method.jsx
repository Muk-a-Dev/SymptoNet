import { useState } from 'react';
import { PROJECT, TRACK_LABEL } from '../content';
import { Note, Choice } from '../components/bits';

const STEPS = [
  ['Simulate', 'Draw 900 cases per diagnosis from hand-written profiles, then add borrowed findings, atypical cases and blank blood results (pipeline/simulate.py).'],
  ['Audit', 'Check ranges, duplicates, blanks, class balance and internal consistency; summarise every finding per diagnosis (pipeline/audit.py).'],
  ['Split', 'Hold out 20% of cases, stratified by diagnosis, with a fixed seed. The same split is used for both tracks.'],
  ['Cross-validate', 'Score six models with 5-fold stratified cross-validation on the training cases only. Blanks are filled and features scaled inside each fold.'],
  ['Select', 'Pick the model with the best mean cross-validated macro-F1. The test set plays no part in the choice.'],
  ['Test', 'Refit every model on all training cases and score it once on the held-out cases: accuracy, balanced accuracy, macro-F1, ROC-AUC, log loss, calibration, per-class scores and confusion matrix (pipeline/train.py).'],
  ['Explain', 'Permutation importance for the selected model, ten repeats per feature, and a list of every misclassified test case (pipeline/explain.py).'],
];

function apa() {
  const names = PROJECT.authors.map((n) => {
    const parts = n.split(' ');
    const last = parts.pop();
    return `${last}, ${parts.map((p) => `${p[0]}.`).join(' ')}`;
  });
  const who = names.length > 1 ? `${names.slice(0, -1).join(', ')}, & ${names.at(-1)}` : names[0];
  return `${who} (${PROJECT.year}). ${PROJECT.name}: ${PROJECT.title} [${PROJECT.programme} project]. ${PROJECT.department}, ${PROJECT.institution}.`;
}

function bibtex() {
  const authors = PROJECT.authors.map((n) => {
    const parts = n.split(' ');
    const last = parts.pop();
    return `${last}, ${parts.join(' ')}`;
  });
  const lines = [
    `@misc{medilensai${PROJECT.year},`,
    `  title        = {{${PROJECT.name}}: ${PROJECT.title}},`,
    `  author       = {${authors.join(' and ')}},`,
    `  year         = {${PROJECT.year}},`,
    `  howpublished = {${PROJECT.programme}, ${PROJECT.institution}},`,
  ];
  if (PROJECT.repository) lines.push(`  url          = {${PROJECT.repository}},`);
  lines.push(`  note         = {Simulated data; not for clinical use}`, '}');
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
        Seven steps, each a script you can run on its own. Nothing on this site is typed in by hand except the
        descriptions; every number is read from the pipeline's output.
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
          <h3 style={{ marginTop: 0 }}>Track A · {TRACK_LABEL.A.long}</h3>
          <p>
            History, symptoms, examination and routine blood tests: what a clinician has before ordering a
            disease-specific test. This is the question the study is about.
          </p>
        </div>
        <div className="prose">
          <h3 style={{ marginTop: 0 }}>Track B · {TRACK_LABEL.B.long}</h3>
          <p>
            Adds seven rapid or laboratory tests. Their results are simulated from the true diagnosis, so a model can
            read the answer from them. The gap between the tracks measures that shortcut.
          </p>
        </div>
      </div>

      <h2>Limitations</h2>
      <div className="prose">
        <ul>
          <li>
            <b>The data are simulated.</b> The profiles encode our reading of textbook descriptions. The models learn
            those assumptions, and their scores say little about real patients.
          </li>
          <li>
            <b>Balanced classes.</b> Real case mixes are uneven and change with place and season.
          </li>
          <li>
            <b>One diagnosis per case.</b> Co-infection and diseases outside the seven groups are not represented.
          </li>
          <li>
            <b>Independent findings.</b> Apart from fever and illness length, findings are drawn independently
            within a profile, so realistic correlations (between ALT and bilirubin, say) are only partly present.
          </li>
          <li>
            <b>Importance is not causation.</b> Permutation importance describes this model on these data.
          </li>
          <li>
            <b>The non-specific group</b> is a modelling device. Being placed in it does not mean a person is well.
          </li>
        </ul>
      </div>
      <Note>
        Using a model like this with patients would need ethics approval, real data, external validation, calibration
        to the local population and clinical oversight.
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
      <pre className="cmd">{`python -m pipeline.simulate    # data/cases.csv
python -m pipeline.audit       # artifacts/audit.json, classes.json
python -m pipeline.train       # artifacts/models_*.json, models/*.joblib
python -m pipeline.explain     # artifacts/importance_*.json
python -m pytest tests`}</pre>
      <p className="ink2" style={{ fontSize: '0.86rem', marginTop: 8 }}>
        Full set-up instructions are in the README. Training takes two to three minutes on a laptop.
      </p>
    </>
  );
}
