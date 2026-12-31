import React, { useEffect, useRef, useState } from 'react';
import { demandOf, solveDate, windowOf, windowText } from '../problem';

function Column({ title, items, excluded, onChange, describe }) {
  const [query, setQuery] = useState('');
  const rows = items
    .map((item, index) => ({ index, ...describe(item) }))
    .filter((row) => `${row.title} ${row.detail}`.toLowerCase().includes(query.toLowerCase()));
  const toggle = (index) =>
    onChange(excluded.includes(index) ? excluded.filter((i) => i !== index) : [...excluded, index]);
  const setShown = (on) => {
    const shown = rows.map((r) => r.index);
    onChange(on ? excluded.filter((i) => !shown.includes(i)) : [...new Set([...excluded, ...shown])]);
  };

  return (
    <section>
      <h3>{title}: {items.length - excluded.length} of {items.length}</h3>
      <input type="search" placeholder={`Search ${title.toLowerCase()}`} value={query}
        onChange={(e) => setQuery(e.target.value)} aria-label={`Search ${title.toLowerCase()}`} />
      <div className="bulk">
        <button type="button" className="link" onClick={() => setShown(true)}>Select shown</button>
        <button type="button" className="link" onClick={() => setShown(false)}>Clear shown</button>
      </div>
      <ul>
        {rows.map((row) => (
          <li key={row.index}>
            <label>
              <input type="checkbox" checked={!excluded.includes(row.index)} onChange={() => toggle(row.index)} />
              <span><strong>{row.title}</strong><small>{row.detail}</small></span>
            </label>
          </li>
        ))}
        {!rows.length && <li className="muted">No matches.</li>}
      </ul>
    </section>
  );
}

export default function SelectionDialog({ data, excluded, onConfirm, onClose }) {
  const dialog = useRef(null);
  const [draft, setDraft] = useState(excluded);
  const date = solveDate(data);
  useEffect(() => { dialog.current.showModal(); }, []);
  const empty = draft.vehicles.length === data.vehicles.length || draft.customers.length === data.customers.length;

  return (
    <dialog ref={dialog} onClose={onClose} aria-label="Choose vehicles and customers">
      <header><h2>Choose vehicles and customers</h2></header>
      <div className="columns">
        <Column title="Vehicles" items={data.vehicles} excluded={draft.vehicles}
          onChange={(vehicles) => setDraft((d) => ({ ...d, vehicles }))}
          describe={(v) => ({
            title: v.id,
            detail: `${v.type ? `${v.type}, ` : ''}${v.capacity_units} units, ${windowText(v.time_window)}`,
          })} />
        <Column title="Customers" items={data.customers} excluded={draft.customers}
          onChange={(customers) => setDraft((d) => ({ ...d, customers }))}
          describe={(c) => ({
            title: c.name || c.id,
            detail: `${demandOf(c, date)} units, ${windowText(windowOf(c, date))}`,
          })} />
      </div>
      <footer>
        {empty && <small>Keep at least one of each.</small>}
        <button type="button" className="button" onClick={onClose}>Cancel</button>
        <button type="button" className="button primary" disabled={empty} onClick={() => onConfirm(draft)}>
          Use selection
        </button>
      </footer>
    </dialog>
  );
}
