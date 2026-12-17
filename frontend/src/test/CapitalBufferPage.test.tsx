import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { CapitalBufferPage } from '../pages/CapitalBufferPage';
import * as banksApi from '../api/banks';
import * as scenariosApi from '../api/scenarios';

const mockBanks = [
  { id: 1, name: 'Bank A', capital: '1000.0000', total_assets: '10000.0000', total_liabilities: '9000.0000', cash: '1000.0000', risk_weighted_assets: '8000.0000', status: 'ACTIVE' },
  { id: 2, name: 'Bank B', capital: '600.0000', total_assets: '6000.0000', total_liabilities: '5400.0000', cash: '800.0000', risk_weighted_assets: '5000.0000', status: 'ACTIVE' },
  { id: 5, name: 'Bank E', capital: '800.0000', total_assets: '6000.0000', total_liabilities: '4700.0000', cash: '500.0000', risk_weighted_assets: '6000.0000', status: 'ACTIVE' },
];

describe('CapitalBufferPage Integration', () => {
  beforeEach(() => {
    vi.spyOn(banksApi, 'fetchBanks').mockResolvedValue(mockBanks as any);
    vi.spyOn(scenariosApi, 'runScenario').mockImplementation(async (req) => {
      const buffer = parseFloat(req.capital_buffer_ratio || '0');
      const isHalted = buffer >= 0.20;
      return {
        scenario: {
          scenario_name: req.scenario_name || 'Buffer Test',
          initial_default_bank_ids: req.initial_default_bank_ids,
          capital_ratio_threshold: '0.0800',
          recovery_rate_override: null,
          liquidity_shock_ratio: req.liquidity_shock_ratio || '0.2000',
          capital_buffer_ratio: req.capital_buffer_ratio,
          market_impact_coefficient: '0.00001000',
          maximum_price_impact: '0.7000',
          liquidation_priority: ['GOVERNMENT_BONDS'],
        },
        system_summary: {
          total_banks: 5,
          defaulted_banks: isHalted ? 1 : 5,
          distressed_banks: isHalted ? 1 : 0,
          affected_banks: isHalted ? 2 : 5,
          propagation_rounds: isHalted ? 1 : 3,
          total_capital_loss: isHalted ? '456.5400' : '1440.4700',
          total_credit_loss: isHalted ? '240.0000' : '990.0000',
          total_liquidity_shortfall: '1540.0000',
          total_forced_sale_value: '1591.3000',
          total_realized_loss: '31.4200',
          total_mark_to_market_loss: isHalted ? '216.5400' : '419.0500',
          debtrank_score: isHalted ? '0.1383' : '0.4365',
        },
        bank_summaries: [
          {
            bank_id: 2,
            bank_name: 'Bank B',
            initial_capital: (600 * (1 + buffer)).toString(),
            final_capital: isHalted ? '434.5000' : '0.0000',
            initial_capital_ratio: '0.1200',
            final_capital_ratio: isHalted ? '0.0869' : '0.0000',
            credit_loss: '240.0000',
            realized_loss: '0.0000',
            mark_to_market_loss: '45.5000',
            liquidity_shortfall: '0.0000',
            forced_sale_value: '0.0000',
            final_status: isHalted ? 'DISTRESSED' : 'DEFAULTED',
            default_cause: isHalted ? 'NOT_APPLICABLE' : 'CONTAGION_INDUCED',
          },
        ],
        timeline: [],
      } as any;
    });
  });

  it('renders capital buffer sensitivity matrix and non-linear threshold insight', async () => {
    render(<CapitalBufferPage />);

    await waitFor(() => {
      expect(screen.getByText('Capital Buffer Sensitivity & Cascade Prevention Analysis')).toBeInTheDocument();
      expect(screen.getByText('Capital Buffer Sensitivity Matrix (0% to 30%)')).toBeInTheDocument();
    });

    // Check presence of buffer tiers
    expect(screen.getByText('+0% Buffer')).toBeInTheDocument();
    expect(screen.getByText('+10% Buffer')).toBeInTheDocument();
    expect(screen.getByText('+20% Buffer')).toBeInTheDocument();
    expect(screen.getByText('+30% Buffer')).toBeInTheDocument();

    // Check non-linear insight
    expect(screen.getByText(/The mitigation of systemic risk across capital buffers is strictly/i)).toBeInTheDocument();
  });
});
