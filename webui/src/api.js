export const API_URL = (process.env.REACT_APP_API_URL || 'http://localhost:8000').replace(/\/$/, '');

const headers = (key, extra = {}) => (key ? { ...extra, 'api-key': key } : extra);

async function request(path, { key, ...options } = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers: headers(key, options.headers) });
  } catch {
    throw new Error(`Can't reach the server at ${API_URL}. Start it with "python -m src.app".`);
  }
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    const message = Array.isArray(detail)
      ? detail.slice(0, 3).map((d) => `${d.loc.slice(1).join('.')}: ${d.msg}`).join('; ')
      : detail;
    const error = new Error(message || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return response;
}

const json = (path, options) => request(path, options).then((r) => r.json());

export const getHealth = () => json('/health');
export const getConfig = () => json('/config');
export const getExample = (name) => json(`/examples/${name}`);
export const listResults = (key) => json('/results', { key });
export const getResult = (id, key) => json(`/results/${id}`, { key });
export const deleteResult = (id, key) => request(`/results/${id}`, { key, method: 'DELETE' });

export async function solveStream(payload, params, key, onLog) {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, value]) => value !== '' && value !== null),
  );
  const response = await request(`/solve-stream?${query}`, {
    key,
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split('\n\n');
    buffer = events.pop();
    for (const event of events) {
      const data = JSON.parse(event.replace(/^data: /, ''));
      if (data.type === 'log') onLog(data.message);
      if (data.type === 'error') throw new Error(data.message);
      if (data.type === 'result') return data.data;
    }
  }
  throw new Error('The connection closed before a result arrived. Check "Saved runs".');
}
