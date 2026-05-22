import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import TableDisplay from '../components/TableDisplay';

const table = {
  '2002': { 'net sales': 5742, 'cost of sales': 4139 },
  '2001': { 'net sales': 5363, 'cost of sales': 4128 },
};

describe('TableDisplay', () => {
  it('renders nothing for null table', () => {
    const { container } = render(<TableDisplay table={null} />);
    expect(container.firstChild).toBeNull();
  });

  it('renders nothing for empty table', () => {
    const { container } = render(<TableDisplay table={{}} />);
    expect(container.firstChild).toBeNull();
  });

  it('renders column headers', () => {
    render(<TableDisplay table={table} />);
    expect(screen.getByText('2002')).toBeInTheDocument();
    expect(screen.getByText('2001')).toBeInTheDocument();
  });

  it('capitalises row labels', () => {
    render(<TableDisplay table={table} />);
    expect(screen.getByText('Net sales')).toBeInTheDocument();
    expect(screen.getByText('Cost of sales')).toBeInTheDocument();
  });

  it('formats numbers with toLocaleString', () => {
    render(<TableDisplay table={table} />);
    expect(screen.getByText('5,742')).toBeInTheDocument();
  });

  it('shows — for missing cells', () => {
    const sparse = {
      '2002': { 'net sales': 5742 },
      '2001': { 'net sales': 5363, 'cost of sales': 4128 },
    };
    render(<TableDisplay table={sparse} />);
    expect(screen.getAllByText('—').length).toBeGreaterThan(0);
  });

  it('row order follows first column', () => {
    const ordered = {
      '2002': { 'gross margin': 1603, 'net sales': 5742 },
      '2001': { 'gross margin': 1235, 'net sales': 5363 },
    };
    render(<TableDisplay table={ordered} />);
    const rows = screen.getAllByRole('row');
    // first data row should be Gross margin (from first column key order)
    expect(rows[1].textContent).toMatch(/Gross margin/);
    expect(rows[2].textContent).toMatch(/Net sales/);
  });

  it('appends extra rows from subsequent columns', () => {
    const extra = {
      '2002': { 'net sales': 5742 },
      '2001': { 'net sales': 5363, 'cost of sales': 4128 },
    };
    render(<TableDisplay table={extra} />);
    expect(screen.getByText('Cost of sales')).toBeInTheDocument();
  });
});
