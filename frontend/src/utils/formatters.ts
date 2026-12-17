/**
 * Precision numerical and financial formatters for INR Crores (₹ Cr) and ratios.
 */

export function formatINR(val: string | number | null | undefined, decimals = 2): string {
  if (val === null || val === undefined) return '₹0.00 Cr';
  const num = typeof val === 'string' ? parseFloat(val) : val;
  if (isNaN(num)) return '₹0.00 Cr';
  return `₹${num.toLocaleString('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })} Cr`;
}

export function formatPercent(val: string | number | null | undefined, decimals = 1): string {
  if (val === null || val === undefined) return '0.0%';
  const num = typeof val === 'string' ? parseFloat(val) : val;
  if (isNaN(num)) return '0.0%';
  return `${(num * 100).toFixed(decimals)}%`;
}

export function formatDecimal(val: string | number | null | undefined, decimals = 4): string {
  if (val === null || val === undefined) return '0.0000';
  const num = typeof val === 'string' ? parseFloat(val) : val;
  if (isNaN(num)) return '0.0000';
  return num.toFixed(decimals);
}

export function formatRatio(val: string | number | null | undefined, decimals = 2): string {
  if (val === null || val === undefined) return '0.00';
  const num = typeof val === 'string' ? parseFloat(val) : val;
  if (isNaN(num)) return '0.00';
  return num.toFixed(decimals);
}
