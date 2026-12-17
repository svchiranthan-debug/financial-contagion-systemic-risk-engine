import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { CausalChainView } from '../components/timeline/CausalChainView';

const mockResult: any = {
  scenario: {
    capital_ratio_threshold: '0.0800',
  },
  system_summary: {
    defaulted_banks: 3,
    distressed_banks: 2,
    total_capital_loss: '990.0000',
    debtrank_score: '0.3000',
  },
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
      capital_before: '800.0000',
      capital_after: '0.0000',
      capital_ratio_after: '0.0000',
      resulting_status: 'DEFAULTED',
      default_cause: 'EXOGENOUS_INITIAL_DEFAULT',
      reason: 'Exogenous shock triggered',
    },
    {
      sequence_number: 2,
      propagation_round: 1,
      event_type: 'COUNTERPARTY_LOSS',
      affected_bank_id: 2,
      affected_bank_name: 'Bank B',
      source_bank_id: 5,
      source_bank_name: 'Bank E',
      asset_type: null,
      loss_amount: '240.0000',
      sale_amount: '0.0000',
      realized_loss: '0.0000',
      mtm_loss: '0.0000',
      capital_before: '600.0000',
      capital_after: '360.0000',
      capital_ratio_after: '0.0720',
      resulting_status: 'DEFAULTED',
      default_cause: 'CONTAGION_INDUCED',
      reason: 'CAR below 8.00% threshold',
    },
  ],
};

describe('CausalChainView Component', () => {
  it('correctly formats and sequences round-by-round causal events', () => {
    render(<CausalChainView result={mockResult} />);

    expect(screen.getByText('Why Did This Happen? — Step-by-Step Causal Chain')).toBeInTheDocument();
    expect(screen.getByText('ROUND 0')).toBeInTheDocument();
    expect(screen.getByText('Exogenous Trigger Shock')).toBeInTheDocument();
    expect(screen.getByText('ROUND 1')).toBeInTheDocument();
    expect(screen.getByText('Final Systemic Equilibrium')).toBeInTheDocument();
    expect(screen.getByText(/3 DEFAULTS • 2 DISTRESSED/i)).toBeInTheDocument();
  });
});
