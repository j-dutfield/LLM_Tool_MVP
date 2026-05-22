const STATE = {
  idle:    { border: '#2e3250', label: null },
  loading: { border: '#6c8ef5', label: null },
  na:      { border: '#f5a623', label: 'No Answer' },
  error:   { border: '#e05c5c', label: 'Error' },
  answer:  { border: '#4caf82', label: 'Answer' },
};

function Spinner() {
  return (
    <div
      data-testid="spinner"
      style={{
        width: '20px', height: '20px',
        border: '2px solid #2e3250',
        borderTop: '2px solid #6c8ef5',
        borderRadius: '50%',
        animation: 'spin 0.8s linear infinite',
        margin: '0 auto',
      }}
    />
  );
}

export default function AnswerBox({ answer, isLoading, isEnded, error }) {
  let state = 'idle';
  if (isLoading) state = 'loading';
  else if (error) state = 'error';
  else if (answer?.answer === 'N/A') state = 'na';
  else if (answer) state = 'answer';

  const { border, label } = STATE[state];

  return (
    <div style={{
      position: 'relative',
      background: '#1e2130',
      border: `1px solid ${border}`,
      borderRadius: '8px',
      padding: '16px',
      minHeight: '80px',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
    }}>
      {state === 'idle' && (
        <p style={{ color: '#8892b0', margin: 0, fontSize: '13px' }}>
          Select a record and ask a question.
        </p>
      )}

      {state === 'loading' && <Spinner />}

      {state === 'error' && (
        <>
          <span style={{ color: '#e05c5c', fontSize: '11px', fontWeight: '600', marginBottom: '4px' }}>
            {label}
          </span>
          <p style={{ color: '#e05c5c', margin: 0, fontSize: '14px' }}>{error}</p>
        </>
      )}

      {(state === 'na' || state === 'answer') && (
        <>
          <span style={{
            color: state === 'na' ? '#f5a623' : '#4caf82',
            fontSize: '11px',
            fontWeight: '600',
            marginBottom: '4px',
          }}>
            {label}
          </span>
          <p style={{
            color: state === 'na' ? '#f5a623' : '#e8eaf6',
            margin: 0,
            fontSize: '22px',
            fontWeight: '700',
          }}>
            {answer.answer}
          </p>
        </>
      )}

      {isEnded && state !== 'idle' && state !== 'loading' && (
        <div style={{
          position: 'absolute',
          inset: 0,
          background: 'rgba(15, 17, 23, 0.85)',
          borderRadius: '8px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <p style={{ color: '#8892b0', fontSize: '13px', margin: 0 }}>
            Reset to ask another question.
          </p>
        </div>
      )}

      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
