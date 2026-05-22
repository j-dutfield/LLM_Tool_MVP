const BASE = 'http://localhost:8080';

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, options);
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}

export function fetchRecords() {
  return request('/records');
}

export function fetchRecord(recordId) {
  return request(`/records/${encodeURIComponent(recordId)}`);
}

export function askQuestion(recordId, sessionId, question) {
  return request('/qa', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ record_id: recordId, session_id: sessionId, question }),
  });
}

export function clearSession(sessionId) {
  return request(`/qa/clear?session_id=${encodeURIComponent(sessionId)}`, {
    method: 'POST',
  });
}

export function fetchMetricsLatest() {
  return request('/metrics/latest');
}
