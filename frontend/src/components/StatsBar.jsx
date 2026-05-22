import { useEffect, useState } from 'react';
import { fetchMetricsLatest } from '../api/client';

function StatCard({ label, value }) {
  return (
    <div style={{
      background: '#1e2130',
      border: '1px solid #2e3250',
      borderRadius: '8px',
      padding: '12px 20px',
      minWidth: '160px',
      flex: '1',
    }}>
      <div style={{ color: '#8892b0', fontSize: '12px', marginBottom: '6px' }}>{label}</div>
      <div style={{ color: '#e8eaf6', fontSize: '20px', fontWeight: '600' }}>{value}</div>
    </div>
  );
}

export default function StatsBar() {
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    fetchMetricsLatest()
      .then(data => {
        if (data && Object.keys(data).length > 0) setMetrics(data);
      })
      .catch(() => {});
  }, []);

  if (!metrics) return null;

  const accuracy = (metrics.accuracy * 100).toFixed(1) + '%';
  const responseRate = (metrics.answer_found_rate * 100).toFixed(1) + '%';
  const costPerQ = metrics.number_of_questions_answered > 0
    ? '$' + (metrics.total_cost / metrics.number_of_questions_answered).toFixed(6)
    : 'N/A';
  const avgTime = metrics.total > 0
    ? (metrics.total_test_time / metrics.total).toFixed(1) + 's'
    : 'N/A';

  return (
    <div style={{ marginBottom: '24px' }}>
      <p style={{ color: '#8892b0', fontSize: '11px', marginBottom: '8px', textAlign: 'right' }}>
        *test dataset results
      </p>
      <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
      <StatCard label="Answered Question Accuracy" value={accuracy} />
      <StatCard label="Answer Given Rate" value={responseRate} />
      <StatCard label="Avg Cost per Question" value={costPerQ} />
      <StatCard label="Avg Response Time" value={avgTime} />
      </div>
    </div>
  );
}
