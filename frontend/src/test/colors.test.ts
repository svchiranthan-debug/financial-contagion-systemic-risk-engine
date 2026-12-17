import { describe, it, expect } from 'vitest';
import { getStatusBadgeStyle, getEventTypeColor } from '../utils/colors';

describe('Color & Styling Utilities', () => {
  it('returns appropriate badge styles for bank solvency status', () => {
    const active = getStatusBadgeStyle('ACTIVE');
    expect(active.text).toContain('emerald');
    expect(active.label).toBe('ACTIVE / SOLVENT');

    const distressed = getStatusBadgeStyle('DISTRESSED');
    expect(distressed.text).toContain('amber');
    expect(distressed.label).toContain('DISTRESSED');

    const defaulted = getStatusBadgeStyle('DEFAULTED');
    expect(defaulted.text).toContain('rose');
    expect(defaulted.label).toBe('DEFAULTED');

    const unknown = getStatusBadgeStyle('UNKNOWN_STATUS');
    expect(unknown.label).toBe('UNKNOWN_STATUS');
  });

  it('returns correct badge colors for contagion event types', () => {
    expect(getEventTypeColor('INITIAL_DEFAULT').badgeText).toContain('rose');
    expect(getEventTypeColor('COUNTERPARTY_LOSS').badgeText).toContain('red');
    expect(getEventTypeColor('LIQUIDITY_SHORTFALL').badgeText).toContain('amber');
    expect(getEventTypeColor('FORCED_ASSET_SALE').badgeText).toContain('orange');
    expect(getEventTypeColor('ASSET_PRICE_IMPACT').badgeText).toContain('purple');
    expect(getEventTypeColor('MARK_TO_MARKET_LOSS').badgeText).toContain('pink');
  });
});
