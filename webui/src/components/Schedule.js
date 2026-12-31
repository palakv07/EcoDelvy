import React from 'react';
import { clock, colorFor } from '../problem';

export default function Schedule({ routes, active, onSelect }) {
  const from = Math.floor(Math.min(...routes.map((r) => r.stops[0].start_min)) / 60) * 60;
  const to = Math.ceil(Math.max(...routes.map((r) => r.stops[r.stops.length - 1].arrival_min)) / 60) * 60;
  const span = Math.max(to - from, 60);
  const place = (start, end) => ({ left: `${((start - from) / span) * 100}%`, width: `${((end - start) / span) * 100}%` });
  const step = Math.max(1, Math.ceil(span / 60 / 8)) * 60;
  const ticks = Array.from({ length: Math.floor(span / step) + 1 }, (_, i) => from + i * step);

  return (
    <section className="panel">
      <h2>Schedule</h2>
      <p className="muted">Solid blocks are unloading, thin lines are driving, hatched blocks are waiting.</p>
      <div className="schedule-scroll">
        <div className="schedule">
          <div className="axis">
            {ticks.map((t) => <span key={t} style={{ left: `${((t - from) / span) * 100}%` }}>{clock(t)}</span>)}
          </div>
          {routes.map((route, index) => (
            <button type="button" key={route.vehicle_id} aria-pressed={active === route.vehicle_id}
              className="lane" style={{ '--route': colorFor(index) }} onClick={() => onSelect(route.vehicle_id)}>
              <span className="lane-name">{route.vehicle_id}</span>
              <span className="track">
                {route.stops.slice(1).map((stop, i) => (
                  <React.Fragment key={i}>
                    <i className="drive" style={place(route.stops[i].departure_min, stop.arrival_min)} />
                    {stop.start_min > stop.arrival_min && <i className="wait" style={place(stop.arrival_min, stop.start_min)} />}
                    {stop.type === 'customer' && (
                      <i className="serve" style={place(stop.start_min, stop.departure_min)}
                        title={`${stop.name}: ${stop.start}–${clock(stop.departure_min)}`} />
                    )}
                  </React.Fragment>
                ))}
              </span>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
