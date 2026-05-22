import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';

vi.mock('../api/client', () => ({
  fetchMetricsLatest: vi.fn(),
}));
import { fetchMetricsLatest } from '../api/client';
import StatsBar from '../components/StatsBar';

const mockMetrics = {
  accuracy: 0.75,
  answer_found_rate: 0.90,
  total_cost: 0.01,
  number_of_questions_answered: 100,
  total_test_time: 200,
  total: 50,
};

beforeEach(() => vi.resetAllMocks());

describe('StatsBar', () => {
  it('renders nothing when metrics is empty', async () => {
    fetchMetricsLatest.mockResolvedValue({});
    const { container } = render(<StatsBar />);
    await waitFor(() => expect(fetchMetricsLatest).toHaveBeenCalled());
    expect(container.firstChild).toBeNull();
  });

  it('renders nothing when fetch fails', async () => {
    fetchMetricsLatest.mockRejectedValue(new Error('Network error'));
    const { container } = render(<StatsBar />);
    await waitFor(() => expect(fetchMetricsLatest).toHaveBeenCalled());
    expect(container.firstChild).toBeNull();
  });

  it('renders 4 stat cards when metrics present', async () => {
    fetchMetricsLatest.mockResolvedValue(mockMetrics);
    render(<StatsBar />);
    await screen.findByText('Answer Accuracy');
    expect(screen.getByText('Response Rate')).toBeInTheDocument();
    expect(screen.getByText('Cost per Question')).toBeInTheDocument();
    expect(screen.getByText('Avg Response Time')).toBeInTheDocument();
  });

  it('formats accuracy as percentage', async () => {
    fetchMetricsLatest.mockResolvedValue(mockMetrics);
    render(<StatsBar />);
    await screen.findByText('75.0%');
  });

  it('formats response rate as percentage', async () => {
    fetchMetricsLatest.mockResolvedValue(mockMetrics);
    render(<StatsBar />);
    await screen.findByText('90.0%');
  });

  it('formats cost per question to 6 decimal places', async () => {
    fetchMetricsLatest.mockResolvedValue(mockMetrics);
    render(<StatsBar />);
    await screen.findByText('$0.000100');
  });

  it('formats avg response time in seconds', async () => {
    fetchMetricsLatest.mockResolvedValue(mockMetrics);
    render(<StatsBar />);
    await screen.findByText('4.0s');
  });
});
