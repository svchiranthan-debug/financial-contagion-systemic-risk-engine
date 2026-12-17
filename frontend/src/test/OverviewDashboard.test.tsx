import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { OverviewDashboard } from '../pages/OverviewDashboard';
import * as overviewApi from '../api/overview';
import * as scenariosApi from '../api/scenarios';
import { SystemOverview } from '../types/overview';

const mockOverview: SystemOverview = {
  total_banks: 5,
  total_assets: '100000.0000',
  total_capital: '15000.0000',
  total_liabilities: '85000.0000',
  total_interbank_exposure: '4200.0000',
  average_capital_ratio: '0.1500',
  defaulted_bank_count: 0,
  distressed_bank_count: 1,
  centrality_summary: {
    average_pagerank: 0.2,
    max_betweenness: 0.5,
  },
  top_banks_by_failure_impact: [
    {
      rank: 1,
      bank_id: 5,
      bank_name: 'Apex Commercial Bank',
      metric_value: '2500.0000',
      formatted_metric: 'Loss: ₹ 2,500.00 Cr',
      context_note: 'Triggers 2 defaults',
    },
  ],
  top_banks_by_pagerank: [
    {
      rank: 1,
      bank_id: 1,
      bank_name: 'Alpha Bank',
      metric_value: 0.35,
      formatted_metric: 'PageRank: 0.3500',
      context_note: 'Central clearing node',
    },
  ],
  top_banks_by_exposure_concentration: [
    {
      rank: 1,
      bank_id: 3,
      bank_name: 'Gamma Trust',
      metric_value: '0.4500',
      formatted_metric: 'Claims/Capital: 45.0%',
      context_note: 'Concentrated exposure',
    },
  ],
};

describe('OverviewDashboard Page Integration', () => {
  beforeEach(() => {
    vi.spyOn(overviewApi, 'fetchSystemOverview').mockResolvedValue(mockOverview);
    vi.spyOn(scenariosApi, 'runScenario').mockResolvedValue({
      scenario: {
        scenario_name: 'Benchmark',
        initial_default_bank_ids: [5],
        capital_ratio_threshold: '0.0800',
        recovery_rate_override: '0.1000',
        liquidity_shock_ratio: '0.2000',
        market_impact_coefficient: '0.00001000',
        maximum_price_impact: '0.7000',
        liquidation_priority: ['GOVERNMENT_BONDS'],
      },
      system_summary: {
        total_banks: 5,
        defaulted_banks: 5,
        distressed_banks: 0,
        affected_banks: 5,
        propagation_rounds: 3,
        total_capital_loss: '1440.4700',
        total_credit_loss: '990.0000',
        total_liquidity_shortfall: '1540.0000',
        total_forced_sale_value: '1591.3000',
        total_realized_loss: '31.4200',
        total_mark_to_market_loss: '419.0500',
        debtrank_score: '0.4365',
      },
      bank_summaries: [],
      timeline: [],
    });
  });

  it('renders loading state initially and then displays financial figures from API', async () => {
    const mockNavigateBank = vi.fn();
    const mockNavigateTab = vi.fn();

    render(
      <OverviewDashboard
        onNavigateToBank={mockNavigateBank}
        onNavigateToTab={mockNavigateTab}
      />
    );

    // Initial loading indicator
    expect(screen.getByText(/Aggregating banking network indicators/i)).toBeInTheDocument();

    // Await API data rendering
    await waitFor(() => {
      expect(screen.getByText('Systemic Risk Observatory — Macroprudential Dashboard')).toBeInTheDocument();
    });

    // Check financial figures rendered properly
    expect(screen.getByText('₹15,000 Cr')).toBeInTheDocument();
    expect(screen.getByText('₹4,200 Cr')).toBeInTheDocument();
  });
});
