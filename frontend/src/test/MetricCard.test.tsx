import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MetricCard } from '../components/common/MetricCard';
import { DollarSign } from 'lucide-react';

describe('MetricCard Component', () => {
  it('renders title, value, and subtitle', () => {
    render(
      <MetricCard
        title="Total System Capital"
        value="₹12,500.00 Cr"
        subtitle="Across 5 Institutions"
        icon={DollarSign}
      />
    );

    expect(screen.getByText('Total System Capital')).toBeInTheDocument();
    expect(screen.getByText('₹12,500.00 Cr')).toBeInTheDocument();
    expect(screen.getByText('Across 5 Institutions')).toBeInTheDocument();
  });

  it('renders positive and negative trend indicators', () => {
    const { rerender } = render(
      <MetricCard
        title="Capital Ratio"
        value="12.5%"
        trend={{ text: 'ADEQUATE BUFFER', isPositive: true }}
      />
    );
    expect(screen.getByText('ADEQUATE BUFFER')).toHaveClass('text-emerald-400');

    rerender(
      <MetricCard
        title="Capital Ratio"
        value="6.2%"
        trend={{ text: 'SOLVENCY BREACH', isPositive: false }}
      />
    );
    expect(screen.getByText('SOLVENCY BREACH')).toHaveClass('text-rose-400');
  });
});
