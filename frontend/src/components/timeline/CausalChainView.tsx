import React from 'react';
import { TimelineEvent, UnifiedScenarioResponse } from '@/types/scenario';
import { formatINR, formatPercent } from '@/utils/formatters';
import { ArrowDown, HelpCircle, ShieldAlert, ArrowRight, TrendingDown } from 'lucide-react';

interface CausalChainViewProps {
  result: UnifiedScenarioResponse;
}

interface RoundSummary {
  roundNumber: number;
  events: TimelineEvent[];
  creditLossTotal: number;
  forcedSaleTotal: number;
  mtmLossTotal: number;
  defaultsInRound: string[];
  transfers: string[];
  liquidations: string[];
  explanations: string[];
}

export const CausalChainView: React.FC<CausalChainViewProps> = ({ result }) => {
  const { timeline, system_summary, scenario } = result;

  // Group events by propagation round
  const roundMap: { [round: number]: TimelineEvent[] } = {};
  timeline.forEach((ev) => {
    if (!roundMap[ev.propagation_round]) {
      roundMap[ev.propagation_round] = [];
    }
    roundMap[ev.propagation_round].push(ev);
  });

  const sortedRounds = Object.keys(roundMap)
    .map(Number)
    .sort((a, b) => a - b);

  const roundSummaries: RoundSummary[] = sortedRounds.map((rNum) => {
    const events = roundMap[rNum];
    let creditLossTotal = 0;
    let forcedSaleTotal = 0;
    let mtmLossTotal = 0;
    const defaultsInRound: string[] = [];
    const transfers: string[] = [];
    const liquidations: string[] = [];
    const explanations: string[] = [];

    events.forEach((ev) => {
      const loss = parseFloat(ev.loss_amount) || 0;
      const sale = parseFloat(ev.sale_amount) || 0;
      const mtm = parseFloat(ev.mtm_loss) || 0;

      if (ev.event_type === 'COUNTERPARTY_LOSS') {
        creditLossTotal += loss;
        const sourceName = ev.source_bank_name || 'Failed Counterparty';
        transfers.push(
          `${formatINR(loss, 0)} credit loss transferred from ${sourceName} to ${ev.affected_bank_name}`
        );
      } else if (ev.event_type === 'FORCED_ASSET_SALE') {
        forcedSaleTotal += sale;
        liquidations.push(
          `${ev.affected_bank_name} liquidated ${formatINR(sale, 0)} of ${
            ev.asset_type || 'securities'
          }`
        );
      } else if (ev.event_type === 'MARK_TO_MARKET_LOSS') {
        mtmLossTotal += mtm;
      } else if (ev.event_type === 'INITIAL_DEFAULT' || ev.event_type === 'BANK_DEFAULT') {
        if (!defaultsInRound.includes(ev.affected_bank_name)) {
          defaultsInRound.push(ev.affected_bank_name);
        }
      }

      // Add unique reason if informative
      if (ev.reason && !explanations.includes(ev.reason)) {
        explanations.push(ev.reason);
      }
    });

    return {
      roundNumber: rNum,
      events,
      creditLossTotal,
      forcedSaleTotal,
      mtmLossTotal,
      defaultsInRound,
      transfers,
      liquidations,
      explanations,
    };
  });

  return (
    <div className="inst-card p-5 space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-200">
        <div className="flex items-center gap-2">
          <HelpCircle className="w-4 h-4 text-slate-700" />
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900">
            Why Did This Happen? — Step-by-Step Causal Chain
          </h3>
        </div>
        <span className="text-[11px] text-slate-500 font-mono">
          DYNAMIC DUAL-CHANNEL EVENT SEQUENCE
        </span>
      </div>

      {/* Narrative Intro */}
      <div className="p-3 rounded bg-slate-50 border border-slate-200 text-xs text-slate-700 leading-relaxed">
        <span className="font-bold text-slate-900">Causal Summary: </span>
        The initial exogenous failure of{' '}
        <span className="font-semibold text-rose-700">
          {timeline.find((e) => e.event_type === 'INITIAL_DEFAULT')?.affected_bank_name || 'Trigger Bank'}
        </span>{' '}
        transmitted bilateral contractual credit losses to exposed lending creditors. As counterparty equity was absorbed, capital adequacy ratios (CAR) fell below the{' '}
        <span className="font-mono font-semibold text-slate-900">
          {(parseFloat(scenario.capital_ratio_threshold) * 100).toFixed(1)}%
        </span>{' '}
        solvency threshold, causing secondary insolvencies and liquidity fire-sales across the network.
      </div>

      {/* Step-by-Step Causal Chain Flow */}
      <div className="space-y-3 pt-2">
        {roundSummaries.map((r, idx) => (
          <div key={r.roundNumber} className="relative">
            <div className="p-3.5 rounded bg-white border border-slate-200 hover:border-slate-300 transition-colors shadow-xs space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-900 text-white">
                    ROUND {r.roundNumber}
                  </span>
                  <span className="text-xs font-bold text-slate-900">
                    {r.roundNumber === 0
                      ? 'Exogenous Trigger Shock'
                      : r.defaultsInRound.length > 0
                      ? `Contagion Cascade Escalation (${r.defaultsInRound.join(', ')} Defaulted)`
                      : 'Loss Absorption & Portfolio Devaluation'}
                  </span>
                </div>

                {r.creditLossTotal + r.mtmLossTotal > 0 && (
                  <span className="text-xs font-mono font-bold text-rose-700">
                    -₹{(r.creditLossTotal + r.mtmLossTotal).toFixed(0)} Cr Loss
                  </span>
                )}
              </div>

              {/* Round Events List */}
              <div className="space-y-1.5 text-xs text-slate-700 pl-2 border-l-2 border-slate-200">
                {r.transfers.map((t, tIdx) => (
                  <div key={tIdx} className="flex items-center gap-1.5 text-rose-700 font-medium">
                    <ArrowRight className="w-3.5 h-3.5 shrink-0" />
                    <span>{t}</span>
                  </div>
                ))}

                {r.liquidations.map((liq, lIdx) => (
                  <div key={lIdx} className="flex items-center gap-1.5 text-amber-700 font-medium">
                    <TrendingDown className="w-3.5 h-3.5 shrink-0" />
                    <span>{liq}</span>
                  </div>
                ))}

                {r.explanations.map((exp, eIdx) => (
                  <p key={eIdx} className="text-slate-600 text-[11px] leading-relaxed">
                    {exp}
                  </p>
                ))}
              </div>
            </div>

            {/* Downward Connector Arrow */}
            {idx < roundSummaries.length - 1 && (
              <div className="flex justify-center my-1.5 text-slate-400">
                <ArrowDown className="w-3.5 h-3.5" />
              </div>
            )}
          </div>
        ))}

        {/* Final Equilibrium State */}
        <div className="p-3.5 rounded bg-slate-900 text-white space-y-1.5">
          <div className="flex items-center justify-between text-xs font-bold uppercase tracking-wider">
            <span className="flex items-center gap-1.5">
              <ShieldAlert className="w-4 h-4 text-rose-400" />
              Final Systemic Equilibrium
            </span>
            <span className="font-mono text-rose-300">
              {system_summary.defaulted_banks} DEFAULTS • {system_summary.distressed_banks} DISTRESSED
            </span>
          </div>
          <div className="flex justify-between text-xs text-slate-300 border-t border-slate-800 pt-1.5 font-mono">
            <span>Total Capital Destroyed:</span>
            <span className="font-bold text-white">
              {formatINR(system_summary.total_capital_loss, 2)} ({formatPercent(system_summary.debtrank_score, 2)} DebtRank)
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
