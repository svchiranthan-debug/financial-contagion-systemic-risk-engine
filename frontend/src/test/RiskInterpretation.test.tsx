import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { RiskInterpretation } from '../components/common/RiskInterpretation';

const mockCriticalResult: any = {
  scenario: {
    initial_default_bank_ids: [5],
    capital_ratio_threshold: '0.0800',
  },
  system_summary: {
    defaulted_banks: 5,
    distressed_banks: 0,
    debtrank_score: '0.4365',
    total_credit_loss: '990.0000',
    total_realized_loss: '31.4200',
    total_mark_to_market_loss: '419.0500',
  },
  bank_summaries: [
    {
      bank_id: 2,
      bank_name: 'Bank B',
      credit_loss: '240.0000',
      realized_loss: '0.0000',
      mark_to_market_loss: '45.5000',
    },
  ],
};

describe('RiskInterpretation Component', () => {
  it('correctly derives CRITICAL severity, Dual-Channel transmission, and policy recommendations', () => {
    render(<RiskInterpretation result={mockCriticalResult} />);

    expect(screen.getByText('CRITICAL')).toBeInTheDocument();
    expect(screen.getByText('Dual-Channel (Credit Contagion + Liquidity Fire-Sale Spiral)')).toBeInTheDocument();
    expect(screen.getByText('Bank B')).toBeInTheDocument();
    expect(screen.getByText(/Mandate \+15% to \+20% Targeted Capital Buffer/i)).toBeInTheDocument();
  });
});
