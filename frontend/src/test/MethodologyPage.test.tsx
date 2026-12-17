import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MethodologyPage } from '../pages/MethodologyPage';

describe('MethodologyPage Component', () => {
  it('renders all 10 academic methodology sections and toggles accordion details', () => {
    render(<MethodologyPage />);

    expect(screen.getByText('Systemic Contagion & Stress-Testing Methodology')).toBeInTheDocument();

    // Check all 10 section headers
    expect(screen.getByText('1. Financial Network Representation')).toBeInTheDocument();
    expect(screen.getByText('2. Credit Contagion & Loss Transmission')).toBeInTheDocument();
    expect(screen.getByText('3. Capital Adequacy & Solvency Thresholds')).toBeInTheDocument();
    expect(screen.getByText('4. Liquidity Outflow Shocks')).toBeInTheDocument();
    expect(screen.getByText('5. Forced Asset Fire-Sales & Priority')).toBeInTheDocument();
    expect(screen.getByText('6. Endogenous Market Price Impact')).toBeInTheDocument();
    expect(screen.getByText('7. Mark-to-Market (MTM) Cross-Holding Cascades')).toBeInTheDocument();
    expect(screen.getByText('8. Battiston et al. DebtRank Metric')).toBeInTheDocument();
    expect(screen.getByText('9. In-Memory State Isolation & Database Immutability')).toBeInTheDocument();
    expect(screen.getByText('10. Model Assumptions & Scope Limitations')).toBeInTheDocument();

    // Check educational disclaimer
    expect(screen.getByText(/This is a synthetic research and demonstration platform/i)).toBeInTheDocument();

    // Toggle Section 1
    fireEvent.click(screen.getByText('1. Financial Network Representation'));
    expect(screen.getByText(/The interbank financial system is modeled as a directed graph/i)).toBeInTheDocument();
  });
});
