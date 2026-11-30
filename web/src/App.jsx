import { useEffect, useState } from 'react';
import { api } from './api';
import { PROJECT, SECTIONS, TRACK_LABEL } from './content';
import { Choice } from './components/bits';
import Overview from './pages/Overview';
import Diagnoses from './pages/Diagnoses';
import Models from './pages/Models';
import Evaluation from './pages/Evaluation';
import Features from './pages/Features';
import TryCase from './pages/TryCase';
import Data from './pages/Data';
import Method from './pages/Method';

const PAGES = { overview: Overview, diagnoses: Diagnoses, models: Models, evaluation: Evaluation, features: Features, case: TryCase, data: Data, method: Method };

// Routes look like #/evaluation?model=forest&cell=0-1
function readHash() {
  const [path, query = ''] = window.location.hash.replace(/^#\/?/, '').split('?');
  return { page: PAGES[path] ? path : 'overview', params: Object.fromEntries(new URLSearchParams(query)) };
}

export function go(page, params = {}) {
  const q = new URLSearchParams(params).toString();
  window.location.hash = `/${page}${q ? `?${q}` : ''}`;
}

function readTrack() {
  try {
    return localStorage.getItem('medilensai.track') === 'B' ? 'B' : 'A';
  } catch {
    return 'A';
  }
}

export default function App() {
  const [route, setRoute] = useState(readHash);
  const [track, setTrackState] = useState(readTrack);
  const [apiDown, setApiDown] = useState(false);

  useEffect(() => {
    const on = () => {
      const next = readHash();
      setRoute((prev) => {
        if (prev.page !== next.page) window.scrollTo(0, 0);
        return next;
      });
    };
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);

  useEffect(() => {
    let live = true;
    const check = () => api.health().then(() => live && setApiDown(false)).catch(() => live && setApiDown(true));
    check();
    const t = setInterval(check, 20000);
    return () => {
      live = false;
      clearInterval(t);
    };
  }, []);

  const setTrack = (t) => {
    setTrackState(t);
    try {
      localStorage.setItem('medilensai.track', t);
    } catch {
      // storage unavailable; the choice just won't persist
    }
  };

  // A link may carry ?track=A|B (e.g. from Table 1); follow it.
  const linked = route.params.track;
  useEffect(() => {
    if ((linked === 'A' || linked === 'B') && linked !== track) setTrack(linked);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [linked]);

  const Page = PAGES[route.page];
  const no = SECTIONS.findIndex((s) => s.id === route.page) + 1;

  return (
    <div className="frame">
      <aside className="rail">
        <div>
          <a href="#/overview" className="wordmark">
            MediLens <em>AI</em>
          </a>
          <p className="tagline">Seven communicable diseases, six classifiers, one simulated cohort.</p>
        </div>

        <nav aria-label="Sections">
          <ol className="index">
            {SECTIONS.map((s, i) => (
              <li key={s.id}>
                <a href={`#/${s.id}`} aria-current={route.page === s.id ? 'page' : undefined}>
                  <span>§{i + 1}</span>
                  {s.title}
                </a>
              </li>
            ))}
          </ol>
        </nav>

        <fieldset className="track-switch">
          <legend>Feature set</legend>
          {['A', 'B'].map((t) => (
            <label key={t}>
              <input type="radio" name="track" value={t} checked={track === t} onChange={() => setTrack(t)} />
              <b>{t}</b>
              <span>{TRACK_LABEL[t].long}</span>
            </label>
          ))}
        </fieldset>

        <div className="rail-foot">
          {apiDown && <span className="api-down">The API is not responding.</span>}
          {PROJECT.authors.join(' · ')}
          <br />
          {PROJECT.institution}, {PROJECT.year}
          <br />
          <a href="http://127.0.0.1:8100/docs" target="_blank" rel="noreferrer">
            API reference
          </a>
        </div>
      </aside>

      <header className="topbar">
        <div className="topbar-row">
          <a href="#/overview" className="wordmark">
            MediLens <em>AI</em>
          </a>
          <Choice label="Feature set" value={track} onChange={setTrack} options={[['A', 'Track A'], ['B', 'Track B']]} />
        </div>
        <div className="topbar-row">
          <select aria-label="Section" value={route.page} onChange={(e) => go(e.target.value)} style={{ maxWidth: 'none' }}>
            {SECTIONS.map((s, i) => (
              <option key={s.id} value={s.id}>
                §{i + 1} {s.title}
              </option>
            ))}
          </select>
        </div>
        {apiDown && <span className="api-down rust" style={{ fontSize: '0.8rem' }}>The API is not responding.</span>}
      </header>

      <main className="page" id="top">
        <Page track={track} params={route.params} no={no} />
      </main>
    </div>
  );
}
