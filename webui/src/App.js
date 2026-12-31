import React, { useCallback, useEffect, useRef, useState } from 'react';
import { getConfig, getHealth, solveStream } from './api';
import { applySelection } from './problem';
import History from './components/History';
import Progress from './components/Progress';
import Results from './components/Results';
import SelectionDialog from './components/SelectionDialog';
import SetupPanel from './components/SetupPanel';
import './App.css';

const DEFAULTS = {
  solver: 'ortools', time_limit: '30', vehicle_penalty_weight: '', distance_weight: '1', mip_gap: '0.01',
};
const NONE = { vehicles: [], customers: [] };

function restore(storage, key, fallback) {
  try {
    return JSON.parse(storage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
}

function persist(storage, key, value) {
  try {
    storage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage can be full or blocked; the app still works without it.
  }
}

export default function App() {
  const [problem, setProblem] = useState(() => restore(localStorage, 'problem', null));
  const [settings, setSettings] = useState(() => ({ ...DEFAULTS, ...restore(localStorage, 'settings', {}) }));
  const [apiKey, setApiKey] = useState(() => restore(sessionStorage, 'apiKey', ''));
  const [config, setConfig] = useState(null);
  const [server, setServer] = useState('checking');
  const [view, setView] = useState('plan');
  const [editing, setEditing] = useState(false);
  const [result, setResult] = useState(null);
  const [solving, setSolving] = useState(false);
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);
  const main = useRef(null);

  useEffect(() => persist(localStorage, 'problem', problem), [problem]);
  useEffect(() => persist(localStorage, 'settings', settings), [settings]);
  useEffect(() => persist(sessionStorage, 'apiKey', apiKey), [apiKey]);

  useEffect(() => {
    const check = () => getHealth()
      .then(async (health) => {
        const next = await getConfig();
        setConfig(next);
        setServer(health.status);
      })
      .catch(() => setServer('offline'));
    check();
    const timer = setInterval(check, 8000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (config && !config.solvers.includes(settings.solver)) setSettings((s) => ({ ...s, solver: 'ortools' }));
  }, [config, settings.solver]);

  const notify = useCallback((message, kind = 'ok') => setToast({ message, kind }), []);
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), toast.kind === 'error' ? 9000 : 3500);
    return () => clearTimeout(timer);
  }, [toast]);

  const excluded = problem?.excluded || NONE;
  const selected = problem ? applySelection(problem.data, excluded) : null;

  const load = (data, name) => {
    setProblem({ data, name, excluded: NONE });
    setResult(null);
    setError('');
    setView('plan');
    notify(`Loaded ${name}`);
  };

  const solve = async () => {
    setSolving(true);
    setError('');
    setResult(null);
    setLogs([]);
    setView('plan');
    setServer('busy');
    main.current.scrollIntoView?.({ block: 'start' });
    try {
      const response = await solveStream(selected, settings, apiKey, (line) => setLogs((l) => [...l, line]));
      if (response.status === 'no_active_customers') {
        setError('No selected customer has demand on this date. Check demand_units or the date in the file.');
      } else {
        setResult(response);
        notify('Routes solved and saved');
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setSolving(false);
      getHealth().then((h) => setServer(h.status)).catch(() => setServer('offline'));
    }
  };

  const status = { ready: 'Server ready', busy: 'Solver busy', offline: 'Server offline', checking: 'Connecting…' }[server];

  return (
    <div className="app">
      <header className="topbar">
        <h1>Fleet Route Optimizer</h1>
        <nav>
          {[['plan', 'Plan'], ['history', 'Saved runs']].map(([id, label]) => (
            <button type="button" key={id} aria-current={view === id ? 'page' : undefined} onClick={() => setView(id)}>
              {label}
            </button>
          ))}
        </nav>
        <span className={`status ${server}`}>{status}</span>
      </header>

      <div className="layout">
        <SetupPanel problem={problem} selected={selected} onLoad={load} onEdit={() => setEditing(true)}
          settings={settings} onSettings={(patch) => setSettings((s) => ({ ...s, ...patch }))}
          config={config} apiKey={apiKey} onApiKey={setApiKey} onSolve={solve} solving={solving} notify={notify} />
        <main ref={main}>
          {view === 'history' && (
            <History apiKey={apiKey} notify={notify} onOpen={(saved) => { setResult(saved); setError(''); setView('plan'); }} />
          )}
          {view === 'plan' && (
            <>
              {error && <div className="notice bad" role="alert"><strong>Could not solve.</strong> {error}</div>}
              {solving && <Progress logs={logs} timeLimit={settings.time_limit} />}
              {!solving && result && <Results key={result.id} result={result} />}
              {!solving && !result && (
                <div className="empty">
                  <h2>{problem ? 'Ready to plan' : 'Plan your delivery routes'}</h2>
                  <p>
                    {problem
                      ? 'Check the selection and solver settings, then choose “Solve routes”.'
                      : 'Open a problem file with a depot, vehicles and customers, or start with an example.'}
                  </p>
                </div>
              )}
            </>
          )}
        </main>
      </div>

      {editing && problem && (
        <SelectionDialog data={problem.data} excluded={excluded} onClose={() => setEditing(false)}
          onConfirm={(next) => { setProblem({ ...problem, excluded: next }); setEditing(false); }} />
      )}
      {toast && (
        <div className={`toast ${toast.kind}`} role={toast.kind === 'error' ? 'alert' : 'status'}>
          {toast.message}
          <button type="button" onClick={() => setToast(null)} aria-label="Dismiss">✕</button>
        </div>
      )}
    </div>
  );
}
