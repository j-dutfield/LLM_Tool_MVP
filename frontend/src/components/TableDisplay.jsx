export default function TableDisplay({ table }) {
  if (!table || Object.keys(table).length === 0) return null;

  const columns = Object.keys(table);

  // Row order driven by first column; any extras from other columns appended
  const firstColRows = Object.keys(table[columns[0]]);
  const seen = new Set(firstColRows);
  const extraRows = columns.slice(1).flatMap(col => Object.keys(table[col]).filter(r => !seen.has(r)));
  const rows = [...firstColRows, ...extraRows];

  function capitalize(str) {
    if (!str) return str;
    return str.charAt(0).toUpperCase() + str.slice(1);
  }

  function fmt(value) {
    if (value === null || value === undefined || value === '') return '—';
    const num = Number(value);
    if (!isNaN(num)) return num.toLocaleString('en-US');
    return String(value);
  }

  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{
        width: '100%',
        borderCollapse: 'collapse',
        fontSize: '13px',
        color: '#e8eaf6',
        tableLayout: 'auto',
      }}>
        <thead>
          <tr>
            <th style={{ ...thBase, textAlign: 'left', minWidth: '160px', maxWidth: '240px' }} />
            {columns.map(col => (
              <th
                key={col}
                title={col}
                style={{ ...thBase, textAlign: 'right', minWidth: '100px', maxWidth: '180px' }}
              >
                {capitalize(col)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row} style={{ background: i % 2 === 0 ? '#1e2130' : '#181c2a' }}>
              <td style={{ ...tdBase, textAlign: 'left', color: '#8892b0', maxWidth: '240px' }}>
                {capitalize(row)}
              </td>
              {columns.map(col => (
                <td key={col} style={{ ...tdBase, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                  {fmt(table[col]?.[row])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const thBase = {
  padding: '8px 12px',
  color: '#8892b0',
  fontWeight: '600',
  fontSize: '12px',
  borderBottom: '1px solid #2e3250',
  whiteSpace: 'normal',
  wordBreak: 'break-word',
  verticalAlign: 'bottom',
};

const tdBase = {
  padding: '7px 12px',
  borderBottom: '1px solid #2e3250',
  whiteSpace: 'nowrap',
  overflow: 'hidden',
  textOverflow: 'ellipsis',
};
