export const solveDate = (data) =>
  data.date || data.metadata?.date || data.metadata?.date_range?.[0] || 'unknown';

export const demandOf = (customer, date) =>
  (customer.demands_units ? customer.demands_units[date] : customer.demand_units) || 0;

export const windowOf = (customer, date) => customer.time_windows?.[date] || customer.time_window;

export function clock(minutes) {
  const total = Math.round(minutes);
  return `${String(Math.floor(total / 60) % 24).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
}

export const windowText = (w) => (w ? `${clock(w.start_min)}–${clock(w.end_min)}` : 'Any time');

const isPoint = (p) =>
  Array.isArray(p) && p.length === 2 && p.every(Number.isFinite) && Math.abs(p[0]) <= 90 && Math.abs(p[1]) <= 180;

/** Returns a readable problem with the file, or null when it can be used. */
export function validateProblem(data) {
  if (!data || typeof data !== 'object') return 'The file is not a JSON object.';
  if (!isPoint(data.depot?.location)) return 'depot.location must be [latitude, longitude].';
  if (!Array.isArray(data.vehicles) || !data.vehicles.length) return 'Add at least one vehicle.';
  if (!Array.isArray(data.customers) || !data.customers.length) return 'Add at least one customer.';
  const badVehicle = data.vehicles.findIndex((v) => v?.id == null || !(v.capacity_units >= 0));
  if (badVehicle >= 0) return `Vehicle ${badVehicle + 1} needs an id and capacity_units.`;
  const badCustomer = data.customers.findIndex((c) => c?.id == null || !isPoint(c.location));
  if (badCustomer >= 0) return `Customer ${badCustomer + 1} needs an id and a [latitude, longitude] location.`;
  return null;
}

export const applySelection = (data, excluded) => ({
  ...data,
  vehicles: data.vehicles.filter((_, i) => !excluded.vehicles.includes(i)),
  customers: data.customers.filter((_, i) => !excluded.customers.includes(i)),
});

export const ROUTE_COLORS = ['#1d5fd1', '#d1495b', '#0f8a6a', '#8b4fbf', '#c46a00', '#007c91', '#a63d7a', '#5c6b1f'];
export const colorFor = (index) => ROUTE_COLORS[index % ROUTE_COLORS.length];
