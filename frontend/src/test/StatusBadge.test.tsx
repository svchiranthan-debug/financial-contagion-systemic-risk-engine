import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StatusBadge } from '../components/common/StatusBadge';

describe('StatusBadge Component', () => {
  it('renders ACTIVE status correctly', () => {
    render(<StatusBadge status="ACTIVE" />);
    expect(screen.getByText('ACTIVE / SOLVENT')).toBeInTheDocument();
  });

  it('renders DISTRESSED status correctly', () => {
    render(<StatusBadge status="DISTRESSED" />);
    expect(screen.getByText('DISTRESSED (RATIO < 8%)')).toBeInTheDocument();
  });

  it('renders DEFAULTED status correctly', () => {
    render(<StatusBadge status="DEFAULTED" />);
    expect(screen.getByText('DEFAULTED')).toBeInTheDocument();
  });
});
