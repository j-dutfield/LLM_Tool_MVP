import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import DocumentViewer from '../components/DocumentViewer';

const record = {
  pre_text: 'This is context text.',
  post_text: 'These are notes.',
  table: { '2002': { 'net sales': 5742 } },
};

describe('DocumentViewer', () => {
  it('renders nothing when record is null', () => {
    const { container } = render(<DocumentViewer record={null} />);
    expect(container.firstChild).toBeNull();
  });

  it('table section is open by default', () => {
    render(<DocumentViewer record={record} />);
    expect(screen.getByText('Net sales')).toBeInTheDocument();
  });

  it('context section is collapsed by default', () => {
    render(<DocumentViewer record={record} />);
    expect(screen.queryByText('This is context text.')).not.toBeInTheDocument();
  });

  it('notes section is collapsed by default', () => {
    render(<DocumentViewer record={record} />);
    expect(screen.queryByText('These are notes.')).not.toBeInTheDocument();
  });

  it('opens context section on click', async () => {
    render(<DocumentViewer record={record} />);
    await userEvent.click(screen.getByRole('button', { name: /context/i }));
    expect(screen.getByText('This is context text.')).toBeInTheDocument();
  });

  it('opens notes section on click', async () => {
    render(<DocumentViewer record={record} />);
    await userEvent.click(screen.getByRole('button', { name: /notes/i }));
    expect(screen.getByText('These are notes.')).toBeInTheDocument();
  });

  it('closes table section on click', async () => {
    render(<DocumentViewer record={record} />);
    await userEvent.click(screen.getByRole('button', { name: /table/i }));
    expect(screen.queryByText('Net sales')).not.toBeInTheDocument();
  });

  it('toggles section open and closed', async () => {
    render(<DocumentViewer record={record} />);
    const btn = screen.getByRole('button', { name: /context/i });
    await userEvent.click(btn);
    expect(screen.getByText('This is context text.')).toBeInTheDocument();
    await userEvent.click(btn);
    expect(screen.queryByText('This is context text.')).not.toBeInTheDocument();
  });
});
