import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ErrorBanner from '../components/ErrorBanner';

describe('ErrorBanner', () => {
  it('renders nothing when message is null', () => {
    const { container } = render(<ErrorBanner message={null} onDismiss={() => {}} />);
    expect(container.firstChild).toBeNull();
  });

  it('shows the message', () => {
    render(<ErrorBanner message="Backend unreachable" onDismiss={() => {}} />);
    expect(screen.getByText('Backend unreachable')).toBeInTheDocument();
  });

  it('calls onDismiss when × is clicked', async () => {
    const onDismiss = vi.fn();
    render(<ErrorBanner message="Error" onDismiss={onDismiss} />);
    await userEvent.click(screen.getByRole('button', { name: /dismiss/i }));
    expect(onDismiss).toHaveBeenCalledOnce();
  });
});
