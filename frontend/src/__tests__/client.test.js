import { describe, it, expect, vi, beforeEach } from 'vitest';
import { fetchRecords, fetchRecord, askQuestion, clearSession, fetchMetricsLatest } from '../api/client';

function mockOk(data) {
  global.fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: () => Promise.resolve(data),
  });
}

function mockFail(status, text) {
  global.fetch = vi.fn().mockResolvedValue({
    ok: false,
    status,
    text: () => Promise.resolve(text),
    statusText: text,
  });
}

beforeEach(() => { vi.restoreAllMocks(); });

describe('fetchRecords', () => {
  it('calls GET /records and returns data', async () => {
    mockOk({ record_ids: ['id1', 'id2'] });
    const result = await fetchRecords();
    expect(fetch).toHaveBeenCalledWith('http://localhost:8080/records', {});
    expect(result).toEqual({ record_ids: ['id1', 'id2'] });
  });
});

describe('fetchRecord', () => {
  it('encodes the record ID in the URL', async () => {
    mockOk({ pre_text: '', table: {}, post_text: '' });
    await fetchRecord('AAPL/2002/page_23.pdf-1');
    expect(fetch).toHaveBeenCalledWith(
      'http://localhost:8080/records/AAPL%2F2002%2Fpage_23.pdf-1',
      {}
    );
  });
});

describe('askQuestion', () => {
  it('sends POST with correct JSON body', async () => {
    mockOk({ answer: '42', session_id: 'sess1', turn: 1 });
    await askQuestion('rec1', 'sess1', 'What is revenue?');
    expect(fetch).toHaveBeenCalledWith('http://localhost:8080/qa', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ record_id: 'rec1', session_id: 'sess1', question: 'What is revenue?' }),
    });
  });
});

describe('clearSession', () => {
  it('sends POST with session_id as query param', async () => {
    mockOk({ status: 'cleared' });
    await clearSession('abc-123');
    expect(fetch).toHaveBeenCalledWith(
      'http://localhost:8080/qa/clear?session_id=abc-123',
      { method: 'POST' }
    );
  });
});

describe('fetchMetricsLatest', () => {
  it('calls GET /metrics/latest', async () => {
    mockOk({});
    await fetchMetricsLatest();
    expect(fetch).toHaveBeenCalledWith('http://localhost:8080/metrics/latest', {});
  });
});

describe('error handling', () => {
  it('throws on non-2xx response', async () => {
    mockFail(500, 'Internal Server Error');
    await expect(fetchRecords()).rejects.toThrow('Internal Server Error');
  });
});
