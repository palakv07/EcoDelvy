import React, { useRef, useState } from 'react';
import { API_URL, getExample } from '../api';
import { validateProblem } from '../problem';

const EXAMPLES = [['SMALL', '4 stops'], ['MEDIUM', '13 stops'], ['LARGE', '40 stops']];

export default function SetupPanel({
  problem, selected, onLoad, onEdit, settings, onSettings, config, apiKey, onApiKey, onSolve, solving, notify,
}) {
  const input = useRef(null);
  const [loading, setLoading] = useState('');
  const [dragging, setDragging] = useState(false);

  const accept = (data, name) => {
    const issue = validateProblem(data);
    if (issue) notify(`${name}: ${issue}`, 'error');
    else onLoad(data, name);
  };

  const readFile = async (file) => {
    if (!file) return;
    try {
      accept(JSON.parse(await file.text()), file.name);
    } catch (error) {
      notify(`${file.name} is not valid JSON. ${error.message}`, 'error');
    }
  };

  const loadExample = async (size) => {
    setLoading(size);
    try {
      accept(await getExample(`CVRPTW_${size}.json`), `${size.toLowerCase()} example`);
    } catch (error) {
      notify(error.message, 'error');
    } finally {
      setLoading('');
    }
  };

  const field = (name, label, props, hint) => (
    <label className="field">
      <span>{label}</span>
      <input type="number" value={settings[name]} onChange={(e) => onSettings({ [name]: e.target.value })} {...props} />
      {hint && <small>{hint}</small>}
    </label>
  );

  const timeLimit = Number(settings.time_limit);
  const timeError = !(Number.isInteger(timeLimit) && timeLimit >= 1 && timeLimit <= 3600);
  const weightError = !(Number(settings.distance_weight) > 0);
  const blocked = !problem ? 'Load a problem file first.'
    : !selected.vehicles.length || !selected.customers.length ? 'Select at least one vehicle and one customer.'
      : timeError ? 'Time limit must be a whole number from 1 to 3600.'
        : weightError ? 'Distance weight must be above 0.'
          : config?.auth_required && !apiKey ? 'Enter the API key.' : '';

  return (
    <form className="setup" onSubmit={(e) => { e.preventDefault(); if (!blocked) onSolve(); }}>
      <section>
        <h2>Problem</h2>
        <div
          className={`drop ${dragging ? 'over' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); readFile(e.dataTransfer.files[0]); }}
        >
          <button type="button" className="button" onClick={() => input.current.click()} disabled={solving}>
            Open JSON file
          </button>
          <span>or drop it here</span>
          <input ref={input} type="file" accept=".json,application/json" hidden
            onChange={(e) => { readFile(e.target.files[0]); e.target.value = ''; }} />
        </div>
        <div className="examples">
          <span>Try an example</span>
          {EXAMPLES.map(([size, stops]) => (
            <button type="button" className="chip" key={size} disabled={solving || !!loading}
              onClick={() => loadExample(size)}>
              {loading === size ? 'Loading…' : `${size.toLowerCase()}, ${stops}`}
            </button>
          ))}
        </div>
        <a className="link" href={`${API_URL}/download-examples`}>Download example files</a>
        {problem && (
          <div className="loaded">
            <strong>{problem.name}</strong>
            <span>{selected.vehicles.length} of {problem.data.vehicles.length} vehicles</span>
            <span>{selected.customers.length} of {problem.data.customers.length} customers</span>
            <button type="button" className="link" onClick={onEdit} disabled={solving}>Edit selection</button>
          </div>
        )}
      </section>

      <fieldset disabled={solving}>
        <h2>Solver</h2>
        <div className="segmented" role="radiogroup" aria-label="Solver">
          {[['ortools', 'OR-Tools'], ['gurobi', 'Gurobi']].map(([value, label]) => {
            const available = config ? config.solvers.includes(value) : value === 'ortools';
            return (
              <label key={value} title={available ? '' : 'Not installed on the server'}>
                <input type="radio" name="solver" value={value} disabled={!available}
                  checked={settings.solver === value} onChange={() => onSettings({ solver: value })} />
                <span>{label}</span>
              </label>
            );
          })}
        </div>
        {config && !config.solvers.includes('gurobi') && <small>Gurobi is not installed on the server.</small>}
        {field('time_limit', 'Time limit (seconds)', { min: 1, max: 3600 })}
        <details>
          <summary>Advanced settings</summary>
          {field('vehicle_penalty_weight', 'Vehicle penalty', {
            min: 0, placeholder: settings.solver === 'ortools' ? '100000' : '1000',
          }, 'Higher uses fewer vehicles.')}
          {field('distance_weight', 'Distance weight', { min: 0.1, step: 0.1 }, 'Higher favours shorter routes.')}
          {settings.solver === 'gurobi' && field('mip_gap', 'MIP gap', { min: 0, max: 1, step: 0.01 }, '0.01 means 1%.')}
        </details>
        {config?.auth_required && (
          <label className="field">
            <span>API key</span>
            <input type="password" value={apiKey} onChange={(e) => onApiKey(e.target.value)} autoComplete="off" />
          </label>
        )}
      </fieldset>

      <button className="button primary" disabled={!!blocked || solving}>
        {solving ? 'Solving…' : 'Solve routes'}
      </button>
      {blocked && <small>{blocked}</small>}
    </form>
  );
}
