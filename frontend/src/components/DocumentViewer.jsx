import { useState } from 'react';
import TableDisplay from './TableDisplay';

function Section({ title, defaultOpen = false, children }) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div style={{ borderBottom: '1px solid #2e3250' }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: '100%',
          background: 'none',
          border: 'none',
          padding: '10px 16px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          cursor: 'pointer',
          color: '#e8eaf6',
          fontSize: '13px',
          fontWeight: '600',
          textAlign: 'left',
        }}
      >
        <span>{title}</span>
        <span style={{ color: '#8892b0', fontSize: '11px' }}>{open ? '▲' : '▼'}</span>
      </button>
      {open && (
        <div style={{ padding: '0 16px 14px' }}>
          {children}
        </div>
      )}
    </div>
  );
}

export default function DocumentViewer({ record }) {
  if (!record) return null;

  return (
    <div style={{
      background: '#1e2130',
      border: '1px solid #2e3250',
      borderRadius: '8px',
      overflow: 'hidden',
      marginBottom: '20px',
    }}>
      <Section title="Context">
        <p style={{ color: '#e8eaf6', fontSize: '13px', lineHeight: '1.6', margin: 0 }}>
          {record.pre_text || <span style={{ color: '#8892b0' }}>No context available.</span>}
        </p>
      </Section>

      <Section title="Table" defaultOpen>
        <TableDisplay table={record.table} />
      </Section>

      <Section title="Notes">
        <p style={{ color: '#e8eaf6', fontSize: '13px', lineHeight: '1.6', margin: 0 }}>
          {record.post_text || <span style={{ color: '#8892b0' }}>No notes available.</span>}
        </p>
      </Section>
    </div>
  );
}
