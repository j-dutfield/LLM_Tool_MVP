import { useState, useEffect } from 'react';
import { useSession } from './hooks/useSession';
import { fetchRecords, fetchRecord, askQuestion, clearSession } from './api/client';
import StatsBar from './components/StatsBar';
import DocumentViewer from './components/DocumentViewer';
import AnswerBox from './components/AnswerBox';
import ErrorBanner from './components/ErrorBanner';

export default function App() {
  const sessionId = useSession();

  const [recordIds, setRecordIds] = useState([]);
  const [selectedRecordId, setSelectedRecordId] = useState('');
  const [record, setRecord] = useState(null);
  const [answer, setAnswer] = useState(null);
  const [qaError, setQaError] = useState(null);
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isEnded, setIsEnded] = useState(false);
  const [backendError, setBackendError] = useState(null);

  useEffect(() => {
    fetchRecords()
      .then(data => setRecordIds(data.record_ids))
      .catch(err => setBackendError('Backend unreachable — ' + err.message));
  }, []);

  function handleRecordSelect(e) {
    const id = e.target.value;
    setSelectedRecordId(id);
    setRecord(null);
    setAnswer(null);
    setQaError(null);
    setIsEnded(false);
    if (!id) return;
    fetchRecord(id)
      .then(setRecord)
      .catch(err => setBackendError('Failed to load record: ' + err.message));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!question.trim() || !selectedRecordId || isLoading || isEnded) return;
    setIsLoading(true);
    setAnswer(null);
    setQaError(null);
    try {
      const data = await askQuestion(selectedRecordId, sessionId, question);
      setAnswer(data);
      if (data.answer === 'N/A') setIsEnded(true);
    } catch (err) {
      setQaError(err.message);
      setIsEnded(true);
    } finally {
      setIsLoading(false);
    }
  }

  async function handleReset() {
    await clearSession(sessionId).catch(() => {});
    setAnswer(null);
    setQaError(null);
    setQuestion('');
    setIsEnded(false);
  }

  const inputDisabled = !selectedRecordId || isLoading || isEnded;
  const submitDisabled = inputDisabled || !question.trim();

  return (
    <>
      <ErrorBanner message={backendError} onDismiss={() => setBackendError(null)} />
      <div style={{
        maxWidth: '900px',
        margin: '0 auto',
        padding: `${backendError ? '60px' : '40px'} 20px 60px`,
      }}>

        <h1 style={{ fontSize: '22px', fontWeight: '700', marginBottom: '4px' }}>
          Financial Report QA
        </h1>
        <p style={{ color: '#8892b0', fontSize: '13px', marginBottom: '28px' }}>
          By James Dutfield
        </p>

        <StatsBar />

        <div style={{ marginBottom: '20px' }}>
          <label style={{
            display: 'block',
            color: '#8892b0',
            fontSize: '11px',
            fontWeight: '600',
            marginBottom: '6px',
            letterSpacing: '0.08em',
          }}>
            RECORD
          </label>
          <select
            value={selectedRecordId}
            onChange={handleRecordSelect}
            style={{
              width: '100%',
              background: '#1e2130',
              border: '1px solid #2e3250',
              borderRadius: '6px',
              color: selectedRecordId ? '#e8eaf6' : '#8892b0',
              padding: '9px 12px',
            }}
          >
            <option value="">— Select a record —</option>
            {recordIds.map(id => (
              <option key={id} value={id}>{id}</option>
            ))}
          </select>
        </div>

        <DocumentViewer record={record} />

        <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
          <input
            type="text"
            value={question}
            onChange={e => setQuestion(e.target.value)}
            placeholder="Ask a question about the report…"
            disabled={inputDisabled}
            style={{
              flex: 1,
              background: '#1e2130',
              border: '1px solid #2e3250',
              borderRadius: '6px',
              color: '#e8eaf6',
              padding: '9px 12px',
            }}
          />
          <button
            type="submit"
            disabled={submitDisabled}
            style={{
              background: '#6c8ef5',
              border: 'none',
              borderRadius: '6px',
              color: '#fff',
              padding: '9px 20px',
              fontWeight: '600',
              opacity: submitDisabled ? 0.45 : 1,
              transition: 'opacity 0.15s',
            }}
          >
            Submit
          </button>
        </form>

        <AnswerBox answer={answer} isLoading={isLoading} isEnded={isEnded} error={qaError} />

        {(answer !== null || qaError !== null) && (
          <div style={{ marginTop: '12px', textAlign: 'right' }}>
            <button
              onClick={handleReset}
              style={{
                background: 'none',
                border: '1px solid #2e3250',
                borderRadius: '6px',
                color: '#8892b0',
                padding: '7px 16px',
                cursor: 'pointer',
              }}
            >
              Reset
            </button>
          </div>
        )}

      </div>
    </>
  );
}
