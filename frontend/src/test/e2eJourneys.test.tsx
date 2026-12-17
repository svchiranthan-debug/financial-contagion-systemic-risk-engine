import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { App } from '../App';
import * as overviewApi from '../api/overview';
import * as banksApi from '../api/banks';
import * as scenariosApi from '../api/scenarios';
import * as analyticsApi from '../api/analytics';

const mockBanks = [
  { id: 1, name: 'Bank A', capital: '1000.0000', total_assets: '10000.0000', total_liabilities: '9000.0000', cash: '1000.0000', risk_weighted_assets: '8000.0000', status: 'ACTIVE' },
  { id: 2, name: 'Bank B', capital: '600.0000', total_assets: '6000.0000', total_liabilities: '5400.0000', cash: '800.0000', risk_weighted_assets: '5000.0000', status: 'ACTIVE' },
  { id: 3, name: 'Bank C', capital: '500.0000', total_assets: '5000.0000', total_liabilities: '4500.0000', cash: '500.0000', risk_weighted_assets: '4000.0000', status: 'ACTIVE' },
  { id: 4, name: 'Bank D', capital: '400.0000', total_assets: '4000.0000', total_liabilities: '3600.0000', cash: '500.0000', risk_weighted_assets: '3000.0000', status: 'ACTIVE' },
  { id: 5, name: 'Bank E', capital: '800.0000', total_assets: '6000.0000', total_liabilities: '4700.0000', cash: '500.0000', risk_weighted_assets: '6000.0000', status: 'ACTIVE' },
];

const mockOverview = {
  total_banks: 5,
  total_assets: '31000.0000',
  total_capital: '3300.0000',
  total_liabilities: '26800.0000',
  total_interbank_exposure: '1150.0000',
  average_capital_ratio: '0.1250',
  defaulted_bank_count: 0,
  distressed_bank_count: 0,
  centrality_summary: { average_pagerank: 0.2, max_betweenness: 0.5 },
  top_banks_by_failure_impact: [
    { rank: 1, bank_id: 5, bank_name: 'Bank E', metric_value: '1200.0000', formatted_metric: 'Loss: ₹ 1,200.00 Cr', context_note: 'Highest systemic loss' },
  ],
  top_banks_by_pagerank: [
    { rank: 1, bank_id: 2, bank_name: 'Bank B', metric_value: 0.38, formatted_metric: 'PageRank: 0.3800', context_note: 'Central clearing intermediary' },
  ],
  top_banks_by_exposure_concentration: [
    { rank: 1, bank_id: 1, bank_name: 'Bank A', metric_value: '0.5000', formatted_metric: 'Claims/Capital: 50.0%', context_note: 'High bilateral concentration' },
  ],
};

const mockScenarioResponse = {
  scenario: {
    scenario_name: 'Stress Test',
    initial_default_bank_ids: [5],
    capital_ratio_threshold: '0.0800',
    recovery_rate_override: '0.1000',
    liquidity_shock_ratio: '0.2000',
    market_impact_coefficient: '0.00001000',
    maximum_price_impact: '0.7000',
    liquidation_priority: ['GOVERNMENT_BONDS', 'CORPORATE_BONDS', 'EQUITIES'],
  },
  system_summary: {
    total_banks: 5,
    defaulted_banks: 1,
    distressed_banks: 1,
    affected_banks: 2,
    propagation_rounds: 2,
    total_capital_loss: '1245.5000',
    total_credit_loss: '900.0000',
    total_liquidity_shortfall: '450.0000',
    total_forced_sale_value: '470.2000',
    total_realized_loss: '20.2000',
    total_mark_to_market_loss: '325.3000',
    debtrank_score: '0.3774',
  },
  bank_summaries: [
    {
      bank_id: 5,
      bank_name: 'Bank E',
      initial_capital: '800.0000',
      final_capital: '0.0000',
      initial_capital_ratio: '0.1333',
      final_capital_ratio: '0.0000',
      credit_loss: '0.0000',
      realized_loss: '0.0000',
      mark_to_market_loss: '0.0000',
      liquidity_shortfall: '0.0000',
      forced_sale_value: '0.0000',
      final_status: 'DEFAULTED',
      default_cause: 'EXOGENOUS_INITIAL_DEFAULT',
    },
    {
      bank_id: 2,
      bank_name: 'Bank B',
      initial_capital: '600.0000',
      final_capital: '314.5000',
      initial_capital_ratio: '0.1200',
      final_capital_ratio: '0.0629',
      credit_loss: '240.0000',
      realized_loss: '0.0000',
      mark_to_market_loss: '45.5000',
      liquidity_shortfall: '0.0000',
      forced_sale_value: '0.0000',
      final_status: 'DISTRESSED',
      default_cause: 'NOT_APPLICABLE',
    },
  ],
  timeline: [
    {
      sequence_number: 1,
      propagation_round: 0,
      event_type: 'INITIAL_DEFAULT',
      affected_bank_id: 5,
      affected_bank_name: 'Bank E',
      source_bank_id: null,
      source_bank_name: null,
      asset_type: null,
      loss_amount: '800.0000',
      sale_amount: '0.0000',
      realized_loss: '0.0000',
      mtm_loss: '0.0000',
      price_before: null,
      price_after: null,
      capital_before: '800.0000',
      capital_after: '0.0000',
      capital_ratio_after: '0.0000',
      resulting_status: 'DEFAULTED',
      default_cause: 'EXOGENOUS_INITIAL_DEFAULT',
      reason: 'Exogenous failure shock triggered',
    },
  ],
};

const mockComparisonResponse = {
  comparisons: [
    {
      scenario_name: '0% Shock',
      initial_default_bank_ids: [5],
      liquidity_shock_ratio: '0.0000',
      default_count: 1,
      distressed_count: 0,
      affected_count: 1,
      propagation_rounds: 1,
      total_capital_loss: '800.0000',
      credit_loss: '800.0000',
      liquidity_shortfall: '0.0000',
      forced_sale_value: '0.0000',
      realized_loss: '0.0000',
      mtm_loss: '0.0000',
      debtrank_score: '0.2424',
    },
    {
      scenario_name: '20% Shock',
      initial_default_bank_ids: [5],
      liquidity_shock_ratio: '0.2000',
      default_count: 1,
      distressed_count: 1,
      affected_count: 2,
      propagation_rounds: 2,
      total_capital_loss: '1245.5000',
      credit_loss: '900.0000',
      liquidity_shortfall: '450.0000',
      forced_sale_value: '470.2000',
      realized_loss: '20.2000',
      mtm_loss: '325.3000',
      debtrank_score: '0.3774',
    },
  ],
};

const mockRankingsResponse = {
  centrality_ranking: [
    { rank: 1, bank_id: 2, bank_name: 'Bank B', metric_value: 0.38, formatted_metric: 'PageRank: 0.3800', context_note: 'Central node' },
  ],
  concentration_ranking: [
    { rank: 1, bank_id: 1, bank_name: 'Bank A', metric_value: '0.5000', formatted_metric: 'Claims/Capital: 50.0%', context_note: 'High leverage' },
  ],
  failure_impact_ranking: [
    { rank: 1, bank_id: 5, bank_name: 'Bank E', metric_value: '1245.5000', formatted_metric: 'Loss: ₹ 1,245.50 Cr', context_note: 'Causes 1 distress' },
  ],
};

describe('Full-Stack Observatory User Journeys E2E', () => {
  beforeEach(() => {
    vi.spyOn(overviewApi, 'fetchSystemOverview').mockResolvedValue(mockOverview as any);
    vi.spyOn(banksApi, 'fetchBanks').mockResolvedValue(mockBanks as any);
    vi.spyOn(scenariosApi, 'runScenario').mockResolvedValue(mockScenarioResponse as any);
    vi.spyOn(scenariosApi, 'compareScenarios').mockResolvedValue(mockComparisonResponse as any);
    vi.spyOn(analyticsApi, 'fetchSystemicRankings').mockResolvedValue(mockRankingsResponse as any);
    vi.spyOn(analyticsApi, 'evaluateFailureImpact').mockResolvedValue(mockScenarioResponse as any);
  });

  it('Journey 1: Loads Overview Dashboard and verifies macro indicators', async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('SYSTEMIC RISK OBSERVATORY')).toBeInTheDocument();
      expect(screen.getByText('Systemic Risk Observatory — Macroprudential Dashboard')).toBeInTheDocument();
    });

    expect(screen.getByText('₹3,300 Cr')).toBeInTheDocument();
    expect(screen.getByText('₹1,150 Cr')).toBeInTheDocument();
  });

  it('Journey 2: Navigates to Stress Testing, runs simulation and inspects causal timeline', async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getAllByText('Stress Testing')[0]).toBeInTheDocument();
    });

    // Click Stress Testing in sidebar
    fireEvent.click(screen.getAllByText('Stress Testing')[0]);

    await waitFor(() => {
      expect(screen.getByText('Stress Testing & Contagion Simulation Workstation')).toBeInTheDocument();
    });

    // Click Run Stress Test Scenario
    const runBtn = screen.getByText('Run Stress Test Scenario');
    fireEvent.click(runBtn);

    await waitFor(() => {
      expect(screen.getAllByText(/Why Did This Happen/i)[0]).toBeInTheDocument();
      expect(screen.getAllByText(/Automated Risk Interpretation/i)[0]).toBeInTheDocument();
    });
  });

  it('Journey 3: Navigates to Scenario Comparison and inspects comparative table', async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getAllByText('Scenario Comparison')[0]).toBeInTheDocument();
    });

    fireEvent.click(screen.getAllByText('Scenario Comparison')[0]);

    await waitFor(() => {
      expect(screen.getByText('Multi-Scenario Comparative Stress Testing')).toBeInTheDocument();
    });

    // Run Comparison
    const compBtn = screen.getByText('Run Scenario Comparison');
    fireEvent.click(compBtn);

    await waitFor(() => {
      expect(screen.getByText('Comparative Stress Matrix & Systemic Delta Table')).toBeInTheDocument();
    });
  });

  it('Journey 4: Navigates to Systemic Importance and Methodology', async () => {
    render(<App />);

    // Systemic Importance
    fireEvent.click(screen.getAllByText('Systemic Importance')[0]);
    await waitFor(() => {
      expect(screen.getByText('Systemic Importance & Institutional Risk Rankings')).toBeInTheDocument();
      expect(screen.getByText('1. Systemic Failure Impact')).toBeInTheDocument();
      expect(screen.getByText('2. Network Centrality')).toBeInTheDocument();
      expect(screen.getByText('3. Exposure Concentration')).toBeInTheDocument();
    });

    // Methodology
    fireEvent.click(screen.getAllByText('Methodology')[0]);
    await waitFor(() => {
      expect(screen.getByText('Systemic Contagion & Stress-Testing Methodology')).toBeInTheDocument();
      expect(screen.getByText('1. Financial Network Representation')).toBeInTheDocument();
    });
  });

  it('Journey 5: Tests Mobile Drawer Toggle and Keyboard Escape dismissal', async () => {
    render(<App />);

    // Open mobile menu
    const menuBtn = screen.getByLabelText('Open Navigation Menu');
    fireEvent.click(menuBtn);

    // Expect drawer to open and show close button
    const closeBtn = screen.getByLabelText('Close mobile menu');
    expect(closeBtn).toBeInTheDocument();

    // Press Escape
    fireEvent.keyDown(window, { key: 'Escape', code: 'Escape' });

    // Drawer closes
    expect(screen.queryByLabelText('Close mobile menu')).not.toBeInTheDocument();
  });
});
