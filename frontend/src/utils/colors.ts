/**
 * Institutional risk and status badge styling utilities for Light Terminal Theme.
 */

export function getStatusBadgeStyle(status: string): { bg: string; text: string; border: string; label: string } {
  switch (status) {
    case 'ACTIVE':
      return {
        bg: 'bg-emerald-50',
        text: 'text-emerald-700',
        border: 'border-emerald-200',
        label: 'ACTIVE / SOLVENT',
      };
    case 'DISTRESSED':
      return {
        bg: 'bg-amber-50',
        text: 'text-amber-700',
        border: 'border-amber-200',
        label: 'DISTRESSED (RATIO < 8%)',
      };
    case 'DEFAULTED':
      return {
        bg: 'bg-rose-50',
        text: 'text-rose-700',
        border: 'border-rose-200',
        label: 'DEFAULTED',
      };
    default:
      return {
        bg: 'bg-slate-100',
        text: 'text-slate-700',
        border: 'border-slate-200',
        label: status,
      };
  }
}

export function getEventTypeColor(eventType: string): { badgeBg: string; badgeText: string; border: string } {
  switch (eventType) {
    case 'INITIAL_DEFAULT':
    case 'BANK_DEFAULT':
      return { badgeBg: 'bg-rose-50', badgeText: 'text-rose-700', border: 'border-rose-200' };
    case 'COUNTERPARTY_LOSS':
      return { badgeBg: 'bg-red-50', badgeText: 'text-red-700', border: 'border-red-200' };
    case 'LIQUIDITY_SHORTFALL':
      return { badgeBg: 'bg-amber-50', badgeText: 'text-amber-700', border: 'border-amber-200' };
    case 'FORCED_ASSET_SALE':
      return { badgeBg: 'bg-orange-50', badgeText: 'text-orange-700', border: 'border-orange-200' };
    case 'ASSET_PRICE_IMPACT':
      return { badgeBg: 'bg-purple-50', badgeText: 'text-purple-700', border: 'border-purple-200' };
    case 'MARK_TO_MARKET_LOSS':
      return { badgeBg: 'bg-pink-50', badgeText: 'text-pink-700', border: 'border-pink-200' };
    default:
      return { badgeBg: 'bg-slate-100', badgeText: 'text-slate-700', border: 'border-slate-200' };
  }
}
