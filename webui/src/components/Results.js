import React, { useState } from 'react';
import { colorFor } from '../problem';
import RouteMap from './RouteMap';
import Schedule from './Schedule';

function download(result) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' }));
  const link = Object.assign(document.createElement('a'), { href: url, download: `routes-${result.id}.json` });
  link.click();
  URL.revokeObjectURL(url);
}

export default function Results({ result }) {
  const [active, setActive] = useState(null);
  const { summary: s, routes, dropped_customers: dropped } = result;
  const select = (id) => setActive((current) => (current === id ? null : id));
  const metrics = [
    ['Customers served', `${s.customers_served} of ${s.customers_total}`],
    ['Vehicles used', `${s.num_vehicles_used} of ${s.total_vehicles_available}`],
    ['Distance', `${s.total_distance_km.toLocaleString()} km`],
    ['Load factor', `${s.average_saturation_pct}%`],
    ['Total time', s.total_duration],
    ['Driving', s.total_travel],
    ['Unloading', s.total_service],
  ];

  return (
    <div className="results">
      <header className="results-head">
        <div>
          <h2>Routes{result.date !== 'unknown' && ` for ${result.date}`}</h2>
          <p className="muted">
            {result.solver === 'gurobi' ? 'Gurobi' : 'OR-Tools'}, solved in {result.execution_time_seconds}s
          </p>
        </div>
        <button type="button" className="button" onClick={() => download(result)}>Download JSON</button>
      </header>

      {result.distance_source !== 'osrm' && (
        <p className="notice">
          The road service was unavailable for {result.distance_source === 'mixed' ? 'some' : 'all'} legs,
          so those distances are straight-line estimates. Solve again later for road distances.
        </p>
      )}
      {dropped.length > 0 && (
        <div className="notice bad">
          <strong>{dropped.length} {dropped.length === 1 ? 'customer is' : 'customers are'} not served</strong>
          <ul>{dropped.map((d) => <li key={d.customer_id}>{d.name} ({d.demand} units): {d.reason}</li>)}</ul>
        </div>
      )}

      <dl className="metrics">
        {metrics.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
      </dl>

      <div className="board">
        <RouteMap depot={result.depot} routes={routes} dropped={dropped} active={active} />
        <ul className="routes">
          {routes.map((route, index) => {
            const open = active === route.vehicle_id;
            return (
              <li key={route.vehicle_id} style={{ '--route': colorFor(index) }}>
                <button type="button" aria-expanded={open} onClick={() => select(route.vehicle_id)}>
                  <strong>{route.vehicle_id}</strong>
                  <span>{route.start}–{route.end}</span>
                  <small>
                    {route.num_customers} {route.num_customers === 1 ? 'stop' : 'stops'}, {route.distance_km} km,
                    {' '}{route.load_units}/{route.capacity} units
                  </small>
                  <meter min="0" max="100" value={route.saturation_pct} aria-label="Load factor" />
                </button>
                {open && (
                  <ol>
                    {route.stops.map((stop, i) => (
                      <li key={i}>
                        <time>{i === 0 ? stop.start : stop.arrival}</time>
                        <div>
                          <strong>{i === 0 ? 'Leave depot' : stop.type === 'depot' ? 'Return to depot' : stop.name}</strong>
                          {stop.type === 'customer' && (
                            <small>
                              Window {stop.window.join('–')}. Unload {stop.demand} units from {stop.start}.
                              {' '}{stop.leg_km} km drive.
                            </small>
                          )}
                        </div>
                      </li>
                    ))}
                  </ol>
                )}
              </li>
            );
          })}
        </ul>
      </div>
      <Schedule routes={routes} active={active} onSelect={select} />
    </div>
  );
}
