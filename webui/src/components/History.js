import React, { useCallback, useEffect, useState } from 'react';
import { deleteResult, getResult, listResults } from '../api';

export default function History({ apiKey, onOpen, notify }) {
  const [runs, setRuns] = useState(null);
  const [error, setError] = useState('');
  const [confirming, setConfirming] = useState(null);

  const load = useCallback(() => {
    setError('');
    listResults(apiKey).then(setRuns).catch((e) => setError(e.message));
  }, [apiKey]);
  useEffect(load, [load]);

  const open = (id) => getResult(id, apiKey).then(onOpen).catch((e) => notify(e.message, 'error'));
  const remove = async (id) => {
    try {
      await deleteResult(id, apiKey);
      notify('Run deleted');
      load();
    } catch (e) {
      notify(e.message, 'error');
    }
  };

  if (error) {
    return <div className="notice bad">{error} <button type="button" className="link" onClick={load}>Try again</button></div>;
  }
  if (!runs) return <div className="skeleton" role="status" aria-label="Loading saved runs" />;
  if (!runs.length) return <div className="empty"><h2>No saved runs yet</h2><p>Each solved problem is saved here.</p></div>;

  return (
    <ul className="history">
      {runs.map((run) => (
        <li key={run.id}>
          <div>
            <strong>{new Date(run.created_at).toLocaleString()}</strong>
            <small>
              {run.summary.customers_served} of {run.summary.customers_total} customers,
              {' '}{run.summary.num_vehicles_used} vehicles, {run.summary.total_distance_km} km
            </small>
          </div>
          <button type="button" className="button" onClick={() => open(run.id)}>Open</button>
          {confirming === run.id
            ? <button type="button" className="button danger" onClick={() => remove(run.id)} onBlur={() => setConfirming(null)} autoFocus>Confirm delete</button>
            : <button type="button" className="link" onClick={() => setConfirming(run.id)}>Delete</button>}
        </li>
      ))}
    </ul>
  );
}
