import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import AnswerBox from '../components/AnswerBox';

describe('AnswerBox', () => {
  it('shows idle prompt when no state', () => {
    render(<AnswerBox answer={null} isLoading={false} isEnded={false} error={null} />);
    expect(screen.getByText(/select a record and ask a question/i)).toBeInTheDocument();
  });

  it('shows spinner when loading', () => {
    render(<AnswerBox answer={null} isLoading={true} isEnded={false} error={null} />);
    expect(screen.getByTestId('spinner')).toBeInTheDocument();
    expect(screen.queryByText(/select a record/i)).not.toBeInTheDocument();
  });

  it('shows error state', () => {
    render(<AnswerBox answer={null} isLoading={false} isEnded={true} error="Something went wrong" />);
    expect(screen.getByText('Error')).toBeInTheDocument();
    expect(screen.getByText('Something went wrong')).toBeInTheDocument();
  });

  it('shows N/A state', () => {
    render(<AnswerBox answer={{ answer: 'N/A' }} isLoading={false} isEnded={true} error={null} />);
    expect(screen.getByText('No Answer')).toBeInTheDocument();
    expect(screen.getByText('N/A')).toBeInTheDocument();
  });

  it('shows answer state', () => {
    render(<AnswerBox answer={{ answer: '5742' }} isLoading={false} isEnded={false} error={null} />);
    expect(screen.getByText('Answer')).toBeInTheDocument();
    expect(screen.getByText('5742')).toBeInTheDocument();
  });

  it('shows isEnded overlay when answer is present', () => {
    render(<AnswerBox answer={{ answer: '5742' }} isLoading={false} isEnded={true} error={null} />);
    expect(screen.getByText(/reset to ask another question/i)).toBeInTheDocument();
  });

  it('does not show overlay when idle', () => {
    render(<AnswerBox answer={null} isLoading={false} isEnded={false} error={null} />);
    expect(screen.queryByText(/reset to ask another question/i)).not.toBeInTheDocument();
  });
});
