import React, { useEffect, useState } from 'react';
import { fetchBanks } from '@/api/banks';
import { evaluateFailureImpact } from '@/api/analytics';
import { Bank } from '@/types/bank';
import { UnifiedScenarioResponse } from '@/types/scenario';
import { MetricCard } from '@/components/common/MetricCard';
import { SectionHeader } from '@/components/common/SectionHeader';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { StatusBadge } from '@/components/common/StatusBadge';
import { CapitalLossBreakdownChart } from '@/components/charts/CapitalLossBreakdownChart';
import { ContagionTimelineView } from '@/components/timeline/ContagionTimelineView';
import { formatINR, formatPercent } from '@/utils/formatters';
import { Flame, Clock, ShieldAlert, DollarSign } from 'lucide-react';

interface FailureImpactPageProps {
  onNavigateToBank: (id: number) => void;
}

export const FailureImpactPage: React.FC<FailureImpactPageProps> = ({ onNavigateToBank }) => {
  const [banks, setBanks] = useState<Bank[]>([]);
  const [selectedBankId, setSelectedBankId] = useState<number>(1);
  const [liquidityShock, setLiquidityShock] = useState<number>(20);
  const [result, setResult] = useState<UnifiedScenarioResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        const bankList = await fetchBanks();
        setBanks(bankList);

        const defaultId = bankList.length > 0 ? bankList[bankList.length - 1].id : 1;
        setSelectedBankId(defaultId);
        runImpactSimulation(defaultId, 20);
      } catch (err: any) {
        setError(err.message || 'Failed to initialize failure impact page.');
      } finally {
        setInitialLoading(false);
      }
    };
    init();
  }, []);

  const runImpactSimulation = async (bId: number, shockPct: number) => {
    setLoading(true);
    setError(null);
    try {
      const payload = {
        bank_id: bId,
        liquidity_shock_ratio: (shockPct / 100).toFixed(4),
      };
      const res = await evaluateFailureImpact(payload);
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Failure impact simulation failed.');
    } finally {
      setLoading(false);
    }
  };

  if (initialLoading) return <LoadingSpinner message="Initializing Failure Impact Simulator..." />;

  const selectedBank = banks.find((b) => b.id === selectedBankId);

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Single-Bank Default Impact & Vulnerability Analyzer"
        subtitle="Simulate the immediate and cascading systemic destruction if a specific institution suffers an unexpected exogenous default"
        badge="DEBTRANK SIMULATOR"
      />

      {error && <ErrorAlert message={error} />}

      {/* Target Selector & Stress Bar */}
      <div className="inst-card p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-xs font-semibold text-slate-700 block mb-1.5">
              Select Institution to Simulate Default:
            </label>
            <select
              value={selectedBankId}
              onChange={(e) => setSelectedBankId(Number(e.target.value))}
              className="w-full bg-white border border-slate-300 rounded px-3 py-2 text-xs text-slate-900 font-bold focus:outline-none focus:border-slate-500 shadow-xs"
            >
              {banks.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name} (ID: {b.id}) — Capital: {formatINR(b.capital, 0)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex justify-between text-xs font-semibold mb-1.5">
              <span className="text-slate-700">Liquidity Stress Environment:</span>
              <span className="font-mono text-amber-700 font-bold">{liquidityShock}% Deposit Run</span>
            </div>
            <input
              type="range"
              min="0"
              max="50"
              step="5"
              value={liquidityShock}
              onChange={(e) => setLiquidityShock(Number(e.target.value))}
              className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-slate-800"
            />
            <div className="flex justify-between text-[10px] text-slate-500 font-mono mt-1">
              <span>0% (Credit Default Only)</span>
              <span>50% (Catastrophic Run)</span>
            </div>
          </div>
        </div>

        <div className="flex justify-end pt-2 border-t border-slate-200">
          <button
            onClick={() => runImpactSimulation(selectedBankId, liquidityShock)}
            disabled={loading}
            className="flex items-center gap-2 px-5 py-2 rounded text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors disabled:opacity-50"
          >
            <Flame className="w-4 h-4 text-rose-400" />
            <span>{loading ? 'Evaluating Systemic Fallout...' : 'Simulate Single-Bank Default'}</span>
          </button>
        </div>
      </div>

      {/* Impact Results */}
      {result && selectedBank && (
        <div className="space-y-6">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-800 flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-rose-600" />
                Systemic Fallout if '{selectedBank.name}' Defaults
              </h3>
              <span className="text-xs font-mono text-slate-500">
                CASCADE HALTED IN {result.system_summary.propagation_rounds} ROUNDS
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
              <MetricCard
                title="Systemic Capital Destroyed"
                value={formatINR(result.system_summary.total_capital_loss, 2)}
                subtitle="Credit + Haircut + MTM"
                icon={DollarSign}
                severity="danger"
              />
              <MetricCard
                title="Institutional DebtRank"
                value={formatPercent(result.system_summary.debtrank_score, 2)}
                subtitle="Fraction of Total Banking Capital"
                severity="danger"
              />
              <MetricCard
                title="Downstream Defaults"
                value={`${result.system_summary.defaulted_banks} / ${result.system_summary.total_banks}`}
                subtitle={`Distressed: ${result.system_summary.distressed_banks}`}
                severity={result.system_summary.defaulted_banks > 1 ? 'danger' : 'warning'}
              />
              <MetricCard
                title="Liquidity Shortfall"
                value={formatINR(result.system_summary.total_liquidity_shortfall, 2)}
                subtitle={`Sales: ${formatINR(result.system_summary.total_forced_sale_value, 2)}`}
                severity="warning"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Loss Breakdown */}
            <div className="lg:col-span-5 inst-card p-4 space-y-3">
              <div className="flex items-center justify-between pb-2 border-b border-slate-200">
                <span className="text-xs font-bold uppercase tracking-wide text-slate-800">
                  Loss Breakdown Caused by {selectedBank.name}
                </span>
                <span className="text-[10px] font-mono text-slate-500">EXACT RECONCILIATION</span>
              </div>
              <CapitalLossBreakdownChart
                creditLoss={parseFloat(result.system_summary.total_credit_loss) || 0}
                realizedLoss={parseFloat(result.system_summary.total_realized_loss) || 0}
                mtmLoss={parseFloat(result.system_summary.total_mark_to_market_loss) || 0}
              />
            </div>

            {/* Post-Shock Balance Sheet Ledger Table */}
            <div className="lg:col-span-7 inst-card flex flex-col">
              <div className="inst-card-header flex items-center justify-between">
                <span className="font-bold text-xs uppercase tracking-wide text-slate-800">
                  Post-Shock Institutional Solvency Ledger
                </span>
                <span className="text-[11px] text-slate-500 font-mono">
                  {result.bank_summaries.length} INSTITUTIONS
                </span>
              </div>

              <div className="overflow-x-auto flex-1">
                <table className="inst-table">
                  <thead>
                    <tr>
                      <th className="text-left">Bank</th>
                      <th className="text-right">Init Cap</th>
                      <th className="text-right">Final Cap</th>
                      <th className="text-right">Final CAR</th>
                      <th className="text-center">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.bank_summaries.map((b) => (
                      <tr key={b.bank_id} className="hover:bg-slate-50">
                        <td
                          className="font-semibold text-slate-900 cursor-pointer"
                          onClick={() => onNavigateToBank(b.bank_id)}
                        >
                          {b.bank_name}
                        </td>
                        <td className="text-right num-mono text-slate-600">
                          {formatINR(b.initial_capital, 0)}
                        </td>
                        <td className="text-right num-mono font-bold text-slate-900">
                          {formatINR(b.final_capital, 0)}
                        </td>
                        <td className="text-right num-mono font-semibold">
                          <span
                            className={
                              parseFloat(b.final_capital_ratio) < 0.08
                                ? 'text-rose-600'
                                : 'text-slate-900'
                            }
                          >
                            {formatPercent(b.final_capital_ratio, 2)}
                          </span>
                        </td>
                        <td className="text-center">
                          <StatusBadge status={b.final_status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Timeline Audit View */}
          <div className="inst-card p-5 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-slate-700" />
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-800">
                  Forensic Cascade Trace Triggered by '{selectedBank.name}'
                </h3>
              </div>
              <span className="text-[11px] text-slate-500 font-mono">STEP-BY-STEP TRANSMISSION</span>
            </div>
            <ContagionTimelineView events={result.timeline} />
          </div>
        </div>
      )}
    </div>
  );
};
