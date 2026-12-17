import { describe, it, expect } from 'vitest';
import {
  formatINR,
  formatPercent,
  formatDecimal,
  formatRatio,
} from '../utils/formatters';

describe('Financial Numerical Formatters', () => {
  describe('formatINR', () => {
    it('formats numbers to INR Crores currency format', () => {
      expect(formatINR(1250.5)).toBe('₹1,250.50 Cr');
      expect(formatINR('50000.0000')).toBe('₹50,000.00 Cr');
      expect(formatINR(0)).toBe('₹0.00 Cr');
    });

    it('handles null, undefined, and NaN gracefully', () => {
      expect(formatINR(null)).toBe('₹0.00 Cr');
      expect(formatINR(undefined)).toBe('₹0.00 Cr');
      expect(formatINR('invalid_string')).toBe('₹0.00 Cr');
    });

    it('respects custom decimal places', () => {
      expect(formatINR(1500.75, 0)).toBe('₹1,501 Cr');
      expect(formatINR('2000.1234', 4)).toBe('₹2,000.1234 Cr');
    });
  });

  describe('formatPercent', () => {
    it('multiplies ratio by 100 and formats as percentage', () => {
      expect(formatPercent(0.08)).toBe('8.0%');
      expect(formatPercent('0.1425', 2)).toBe('14.25%');
      expect(formatPercent(1.0)).toBe('100.0%');
      expect(formatPercent(0)).toBe('0.0%');
    });

    it('handles null and undefined safely', () => {
      expect(formatPercent(null)).toBe('0.0%');
      expect(formatPercent(undefined)).toBe('0.0%');
      expect(formatPercent('nan')).toBe('0.0%');
    });
  });

  describe('formatDecimal and formatRatio', () => {
    it('formats decimal numbers with fixed precision', () => {
      expect(formatDecimal(0.123456, 4)).toBe('0.1235');
      expect(formatDecimal('0.5', 2)).toBe('0.50');
      expect(formatRatio(0.0825, 2)).toBe('0.08');
    });
  });
});
