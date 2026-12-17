import React from 'react';
import { UnifiedScenarioResponse } from '@/types/scenario';
import { ShieldAlert, AlertTriangle, CheckCircle, Activity, Lightbulb } from 'lucide-react';

interface RiskInterpretationProps {
  result: UnifiedScenarioResponse;
  systemCapital?: number;
}

export const RiskInterpretation: React.FC<RiskInterpretationProps> = ({
  result,
}) => {
  const { system_summary, bank_summaries } = result;

  const totalDefaults = system_summary.defaulted_banks;
  const totalDistressed = system_summary.distressed_banks;
  const debtRankNum = parseFloat(system_summary.debtrank_score) || 0;
  const creditLossNum = parseFloat(system_summary.total_credit_loss) || 0;
  const fireSaleLossNum =
    (parseFloat(system_summary.total_realized_loss) || 0) +
    (parseFloat(system_summary.total_mark_to_market_loss) || 0);

  // Determine Severity
  let severity: 'CRITICAL' | 'DISTRESSED' | 'MODERATE' | 'LOW' = 'LOW';
  let severityBadgeColor = 'bg-emerald-50 text-emerald-700 border-emerald-200';
  let SeverityIcon = CheckCircle;

  if (totalDefaults >= 3 || debtRankNum >= 0.4) {
    severity = 'CRITICAL';
    severityBadgeColor = 'bg-rose-50 text-rose-700 border-rose-200';
    SeverityIcon = ShieldAlert;
  } else if (totalDefaults >= 1 || totalDistressed >= 1 || debtRankNum >= 0.15) {
    severity = 'DISTRESSED';
    severityBadgeColor = 'bg-amber-50 text-amber-700 border-amber-200';
    SeverityIcon = AlertTriangle;
  } else if (debtRankNum > 0.05) {
    severity = 'MODERATE';
    severityBadgeColor = 'bg-blue-50 text-blue-700 border-blue-200';
    SeverityIcon = Activity;
  }

  // Determine Primary Transmission Channel
  let primaryChannel = 'Pure Bilateral Credit Default';
  if (creditLossNum > 0 && fireSaleLossNum > 0) {
    primaryChannel = 'Dual-Channel (Credit Contagion + Liquidity Fire-Sale Spiral)';
  } else if (fireSaleLossNum > creditLossNum) {
    primaryChannel = 'Market Liquidity Devaluation & Fire-Sales';
  }

  // Identify Key Vulnerable / Transmission Hub Bank
  const nonTriggerBanks = bank_summaries.filter(
    (b) => !result.scenario.initial_default_bank_ids.includes(b.bank_id)
  );
  const highestLossBank = nonTriggerBanks.sort(
    (a, b) =>
      parseFloat(b.credit_loss) +
      parseFloat(b.realized_loss) +
      parseFloat(b.mark_to_market_loss) -
      (parseFloat(a.credit_loss) +
        parseFloat(a.realized_loss) +
        parseFloat(a.mark_to_market_loss))
  )[0];

  const transmissionHub = highestLossBank ? highestLossBank.bank_name : 'None Identified';

  // Amplification Mechanism
  let amplificationMechanism =
    'Losses remained contained within initial capital absorption buffers.';
  if (totalDefaults > result.scenario.initial_default_bank_ids.length) {
    amplificationMechanism = `Capital threshold breach (CAR < ${(
      parseFloat(result.scenario.capital_ratio_threshold) * 100
    ).toFixed(
      1
    )}%) at ${transmissionHub}, turning an isolated counterparty failure into a systemic multi-bank cascade.`;
  } else if (fireSaleLossNum > 0) {
    amplificationMechanism =
      'Asset fire-sales depressed market prices, causing mark-to-market losses across common portfolio cross-holdings.';
  }

  // Potential Intervention & Expected Effect
  let potentialIntervention = 'Routine Macroprudential Monitoring';
  let expectedEffect = 'Standard capital buffers are sufficient to absorb current stress.';

  if (totalDefaults >= 3) {
    potentialIntervention =
      'Mandate +15% to +20% Targeted Capital Buffer on Systemic Intermediaries';
    expectedEffect =
      'Maintains CAR above 8.00% at critical transmission hubs (e.g. Bank B), halting contagion propagation.';
  } else if (totalDefaults >= 1 && fireSaleLossNum > 0) {
    potentialIntervention =
      'Activate Standing Central Bank Liquidity Facility / Extended Repo Window';
    expectedEffect =
      'Prevents forced asset fire-sales and eliminates secondary mark-to-market depreciation across the sector.';
  }

  return (
    <div className="inst-card p-4 space-y-3.5">
      <div className="flex items-center justify-between pb-2.5 border-b border-slate-200">
        <div className="flex items-center gap-2">
          <Lightbulb className="w-4 h-4 text-slate-700" />
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-900">
            Automated Risk Interpretation & Decision Summary
          </h4>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="text-[11px] text-slate-500 font-medium">Systemic Severity:</span>
          <span
            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold border ${severityBadgeColor}`}
          >
            <SeverityIcon className="w-3 h-3" />
            {severity}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
        <div className="p-2.5 rounded bg-slate-50 border border-slate-200 space-y-1">
          <span className="text-[10px] font-semibold text-slate-500 uppercase block font-mono">
            Primary Transmission Channel
          </span>
          <p className="font-bold text-slate-900 leading-snug">{primaryChannel}</p>
        </div>

        <div className="p-2.5 rounded bg-slate-50 border border-slate-200 space-y-1">
          <span className="text-[10px] font-semibold text-slate-500 uppercase block font-mono">
            Key Vulnerable Institution
          </span>
          <p className="font-bold text-slate-900 leading-snug">{transmissionHub}</p>
        </div>

        <div className="p-2.5 rounded bg-slate-50 border border-slate-200 space-y-1">
          <span className="text-[10px] font-semibold text-slate-500 uppercase block font-mono">
            Amplification Mechanism
          </span>
          <p className="font-medium text-slate-800 text-[11px] leading-snug">
            {amplificationMechanism}
          </p>
        </div>

        <div className="p-2.5 rounded bg-slate-50 border border-slate-200 space-y-1">
          <span className="text-[10px] font-semibold text-slate-500 uppercase block font-mono">
            Policy Intervention & Outcome
          </span>
          <p className="font-bold text-emerald-800 text-[11px] leading-snug">
            {potentialIntervention}
          </p>
          <p className="text-[10px] text-slate-600 leading-tight mt-0.5">{expectedEffect}</p>
        </div>
      </div>
    </div>
  );
};
