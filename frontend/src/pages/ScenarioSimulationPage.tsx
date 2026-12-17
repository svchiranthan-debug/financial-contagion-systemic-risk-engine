import React, { useEffect, useState } from 'react';
import { fetchBanks } from '@/api/banks';
import { runScenario } from '@/api/scenarios';
import { Bank } from '@/types/bank';
import { UnifiedScenarioResponse } from '@/types/scenario';
import { MetricCard } from '@/components/common/MetricCard';
import { SectionHeader } from '@/components/common/SectionHeader';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { StatusBadge } from '@/components/common/StatusBadge';
import { CapitalLossBreakdownChart } from '@/components/charts/CapitalLossBreakdownChart';
import { CausalChainView } from '@/components/timeline/CausalChainView';
import { RiskInterpretation } from '@/components/common/RiskInterpretation';
import { formatINR, formatPercent } from '@/utils/formatters';
import {
  Play,
  Sliders,
  Building2,
} from 'lucide-react';

interface ScenarioSimulationPageProps {
  initialDefaultBankId?: number;
  onNavigateToBank: (id: number) => void;
}

export const ScenarioSimulationPage: React.FC<ScenarioSimulationPageProps> = ({
  initialDefaultBankId,
  onNavigateToBank,
}) => {
  const [banks, setBanks] = useState<Bank[]>([]);
  const [selectedBankIds, setSelectedBankIds] = useState<number[]>([]);
  const [scenarioName, setScenarioName] = useState<string>('Custom Stress Scenario');
  const [liquidityShock, setLiquidityShock] = useState<number>(20);
  const [recoveryRate, setRecoveryRate] = useState<number>(10);
  const [capitalThreshold, setCapitalThreshold] = useState<number>(8);
  const [impactMultiplier, setImpactMultiplier] = useState<number>(1.0);
  const [capitalBuffer, setCapitalBuffer] = useState<number>(0);

  const [result, setResult] = useState<UnifiedScenarioResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeViewTab, setActiveViewTab] = useState<'causal' | 'ledger' | 'loss-chart'>('causal');

  useEffect(() => {
    const init = async () => {
      try {
        const bankList = await fetchBanks();
        setBanks(bankList);

        const defaultTrigger =
          initialDefaultBankId && bankList.some((b) => b.id === initialDefaultBankId)
            ? [initialDefaultBankId]
            : bankList.length > 0
            ? [bankList[bankList.length - 1].id]
            : [];

        setSelectedBankIds(defaultTrigger);
        if (defaultTrigger.length > 0) {
          executeSimulation(defaultTrigger, 20, 0);
        }
      } catch (err: any) {
        setError(err.message || 'Failed to initialize simulation parameters.');
      } finally {
        setInitialLoading(false);
      }
    };
    init();
  }, [initialDefaultBankId]);

  const executeSimulation = async (triggers: number[], shockPct: number, bufferPct: number) => {
    if (triggers.length === 0) {
      setError('Please select at least one initial default trigger institution.');
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const payload = {
        scenario_name: scenarioName,
        initial_default_bank_ids: triggers,
        liquidity_shock_ratio: (shockPct / 100).toFixed(4),
        recovery_rate_override: (recoveryRate / 100).toFixed(4),
        capital_ratio_threshold: (capitalThreshold / 100).toFixed(4),
        market_impact_multiplier: impactMultiplier.toFixed(4),
        capital_buffer_ratio: (bufferPct / 100).toFixed(4),
      };

      const res = await runScenario(payload);
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Scenario execution failed.');
    } finally {
      setLoading(false);
    }
  };

  const toggleBankSelection = (id: number) => {
    setSelectedBankIds((prev) =>
      prev.includes(id) ? prev.filter((bId) => bId !== id) : [...prev, id]
    );
  };

  if (initialLoading)
    return <LoadingSpinner message="Initializing macroprudential stress-test environment..." />;

  const isStressed =
    selectedBankIds.length > 0 || liquidityShock > 0 || capitalBuffer > 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <SectionHeader
        title="Stress Testing & Contagion Simulation Workstation"
        subtitle="Calibrate exogenous triggers, liquidity runs, recovery haircuts, and capital buffers across the financial network"
        badge="INTERACTIVE STRESS LABORATORY"
      />

      {error && <ErrorAlert message={error} />}

      {/* Baseline vs Stressed State Banner */}
      <div className="p-3 rounded-lg bg-white border border-slate-200 shadow-xs flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <span className="font-bold text-slate-500 uppercase font-mono text-[10px]">
            EVALUATION MODE:
          </span>
          <span
            className={`px-2 py-0.5 rounded text-[11px] font-bold ${
              isStressed
                ? 'bg-rose-50 text-rose-700 border border-rose-200'
                : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
            }`}
          >
            {isStressed ? 'STRESSED COUNTERFACTUAL SCENARIO' : 'BASELINE SYSTEMIC EQUILIBRIUM'}
          </span>
        </div>
        <div className="flex items-center gap-3 text-slate-500 font-mono text-[11px]">
          <span>Trigger(s): {selectedBankIds.length} Bank(s)</span>
          <span>•</span>
          <span>Liq Shock: {liquidityShock}%</span>
          <span>•</span>
          <span>Buffer: +{capitalBuffer}%</span>
        </div>
      </div>

      {/* Main Parameters Configuration Panel */}
      <div className="inst-card p-5 space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200">
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-slate-600" />
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900">
              Scenario Calibration Parameters
            </h3>
          </div>
          <span className="text-[11px] text-slate-500 font-mono">
            DUAL TRANSMISSION CHANNEL SETTINGS
          </span>
        </div>

        {/* Bank Trigger Selector */}
        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-slate-700 block">
            Initial Exogenous Default Trigger(s) (Round 0):
          </label>
          <div className="flex flex-wrap gap-2">
            {banks.map((b) => {
              const isSelected = selectedBankIds.includes(b.id);
              return (
                <button
                  key={b.id}
                  onClick={() => toggleBankSelection(b.id)}
                  type="button"
                  className={`px-3 py-1.5 rounded text-xs font-semibold border transition-colors flex items-center gap-1.5 ${
                    isSelected
                      ? 'bg-rose-900 border-rose-900 text-white shadow-xs'
                      : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <Building2 className="w-3.5 h-3.5" />
                  <span>{b.name}</span>
                  <span className="text-[10px] opacity-75 font-mono">
                    (₹{parseFloat(b.capital).toFixed(0)} Cr)
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Sliders Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs pt-2">
          {/* Liquidity Shock */}
          <div className="p-3 rounded bg-slate-50 border border-slate-200 space-y-1.5">
            <div className="flex justify-between font-semibold">
              <span className="text-slate-700">Liquidity Shock:</span>
              <span className="font-mono font-bold text-amber-700">{liquidityShock}% Outflow</span>
            </div>
            <input
              type="range"
              min="0"
              max="40"
              step="5"
              value={liquidityShock}
              onChange={(e) => setLiquidityShock(Number(e.target.value))}
              className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-slate-800"
            />
            <span className="text-[10px] text-slate-500 block">Short-term liability run</span>
          </div>

          {/* Capital Buffer */}
          <div className="p-3 rounded bg-slate-50 border border-slate-200 space-y-1.5">
            <div className="flex justify-between font-semibold">
              <span className="text-slate-700">Capital Buffer (β):</span>
              <span className="font-mono font-bold text-emerald-700">+{capitalBuffer}% Equity</span>
            </div>
            <input
              type="range"
              min="0"
              max="30"
              step="5"
              value={capitalBuffer}
              onChange={(e) => setCapitalBuffer(Number(e.target.value))}
              className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-slate-800"
            />
            <span className="text-[10px] text-slate-500 block">Additional loss absorption</span>
          </div>

          {/* Recovery Rate */}
          <div className="p-3 rounded bg-slate-50 border border-slate-200 space-y-1.5">
            <div className="flex justify-between font-semibold">
              <span className="text-slate-700">Recovery Rate (R):</span>
              <span className="font-mono font-bold text-slate-900">{recoveryRate}% Recovery</span>
            </div>
            <input
              type="range"
              min="0"
              max="100"
              step="5"
              value={recoveryRate}
              onChange={(e) => setRecoveryRate(Number(e.target.value))}
              className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-slate-800"
            />
            <span className="text-[10px] text-slate-500 block">Post-default recovery fraction</span>
          </div>

          {/* Capital Adequacy Threshold */}
          <div className="p-3 rounded bg-slate-50 border border-slate-200 space-y-1.5">
            <div className="flex justify-between font-semibold">
              <span className="text-slate-700">CAR Threshold (τ):</span>
              <span className="font-mono font-bold text-slate-900">{capitalThreshold.toFixed(1)}% CAR</span>
            </div>
            <input
              type="range"
              min="4"
              max="15"
              step="0.5"
              value={capitalThreshold}
              onChange={(e) => setCapitalThreshold(Number(e.target.value))}
              className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-slate-800"
            />
            <span className="text-[10px] text-slate-500 block">Regulatory insolvency cutoff</span>
          </div>

          {/* Scenario Name & Market Elasticity */}
          <div className="p-3 rounded bg-slate-50 border border-slate-200 space-y-1.5 sm:col-span-2 lg:col-span-4 flex flex-col sm:flex-row gap-3 items-center justify-between">
            <div className="w-full sm:w-1/2">
              <label className="text-slate-700 font-semibold block mb-0.5 text-[11px]">
                Scenario Description / Label:
              </label>
              <input
                type="text"
                value={scenarioName}
                onChange={(e) => setScenarioName(e.target.value)}
                className="w-full bg-white border border-slate-300 rounded px-2.5 py-1 text-xs text-slate-900 font-medium focus:outline-none focus:border-slate-500"
              />
            </div>
            <div className="w-full sm:w-1/2">
              <div className="flex justify-between font-semibold mb-0.5 text-[11px]">
                <span className="text-slate-700">Market Price Impact Elasticity (μ):</span>
                <span className="font-mono font-bold text-slate-900">{impactMultiplier.toFixed(1)}x</span>
              </div>
              <input
                type="range"
                min="0.5"
                max="3.0"
                step="0.1"
                value={impactMultiplier}
                onChange={(e) => setImpactMultiplier(Number(e.target.value))}
                className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-slate-800"
              />
            </div>
          </div>
        </div>

        {/* Primary Action Button */}
        <div className="pt-2 flex justify-end">
          <button
            onClick={() => executeSimulation(selectedBankIds, liquidityShock, capitalBuffer)}
            disabled={loading}
            className="flex items-center gap-2 px-5 py-2 rounded text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors disabled:opacity-50"
          >
            <Play className="w-4 h-4 fill-white" />
            <span>{loading ? 'Propagating Contagion...' : 'Run Stress Test Scenario'}</span>
          </button>
        </div>
      </div>

      {/* Simulation Results Section */}
      {result && (
        <div className="space-y-6">
          {/* Executive KPI Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-4 gap-3">
            <MetricCard
              title="Systemic Capital Loss"
              value={formatINR(result.system_summary.total_capital_loss, 2)}
              subtitle={`Propagation Rounds: ${result.system_summary.propagation_rounds}`}
              severity="danger"
            />
            <MetricCard
              title="Banks Defaulted"
              value={`${result.system_summary.defaulted_banks} / ${result.system_summary.total_banks}`}
              subtitle={`Distressed: ${result.system_summary.distressed_banks}`}
              severity={result.system_summary.defaulted_banks > 0 ? 'danger' : 'normal'}
            />
            <MetricCard
              title="DebtRank Index"
              value={formatPercent(result.system_summary.debtrank_score, 2)}
              subtitle="Fraction System Equity Destroyed"
              severity="danger"
            />
            <MetricCard
              title="Liquidity Shortfall"
              value={formatINR(result.system_summary.total_liquidity_shortfall, 2)}
              subtitle={`Forced Sales: ${formatINR(result.system_summary.total_forced_sale_value, 2)}`}
              severity="warning"
            />
          </div>

          {/* Section 10: Automated Risk Interpretation & Decision Summary */}
          <RiskInterpretation result={result} />

          {/* View Tab Switcher */}
          <div className="flex border-b border-slate-200 text-xs font-bold">
            <button
              onClick={() => setActiveViewTab('causal')}
              className={`py-2 px-4 border-b-2 transition-colors ${
                activeViewTab === 'causal'
                  ? 'border-slate-900 text-slate-900'
                  : 'border-transparent text-slate-500 hover:text-slate-700'
              }`}
            >
              Why Did This Happen? (Causal Chain)
            </button>
            <button
              onClick={() => setActiveViewTab('ledger')}
              className={`py-2 px-4 border-b-2 transition-colors ${
                activeViewTab === 'ledger'
                  ? 'border-slate-900 text-slate-900'
                  : 'border-transparent text-slate-500 hover:text-slate-700'
              }`}
            >
              Post-Shock Bank Balance Sheet Ledger
            </button>
            <button
              onClick={() => setActiveViewTab('loss-chart')}
              className={`py-2 px-4 border-b-2 transition-colors ${
                activeViewTab === 'loss-chart'
                  ? 'border-slate-900 text-slate-900'
                  : 'border-transparent text-slate-500 hover:text-slate-700'
              }`}
            >
              Loss Channel Decomposition Chart
            </button>
          </div>

          {/* Active View Content */}
          {activeViewTab === 'causal' && <CausalChainView result={result} />}

          {activeViewTab === 'ledger' && (
            <div className="inst-card flex flex-col">
              <div className="inst-card-header flex items-center justify-between">
                <span className="font-bold text-xs uppercase tracking-wide text-slate-800">
                  Bank-by-Bank Capital & Solvency Ledger
                </span>
                <span className="text-[11px] text-slate-500 font-mono">
                  {result.bank_summaries.length} INSTITUTIONS
                </span>
              </div>
              <div className="overflow-x-auto">
                <table className="inst-table">
                  <thead>
                    <tr>
                      <th className="text-left">Institution</th>
                      <th className="text-right">Initial Capital</th>
                      <th className="text-right">Remaining</th>
                      <th className="text-right">Initial CAR</th>
                      <th className="text-right">Final CAR</th>
                      <th className="text-right">Credit Loss</th>
                      <th className="text-right">MTM Loss</th>
                      <th className="text-center">Final Status</th>
                      <th className="text-center">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.bank_summaries.map((b) => (
                      <tr key={b.bank_id} className="hover:bg-slate-50">
                        <td className="font-bold text-slate-900">{b.bank_name}</td>
                        <td className="text-right font-mono text-slate-700">
                          {formatINR(b.initial_capital, 2)}
                        </td>
                        <td className="text-right font-mono font-bold text-slate-900">
                          {formatINR(b.final_capital, 2)}
                        </td>
                        <td className="text-right font-mono text-slate-700">
                          {formatPercent(b.initial_capital_ratio, 2)}
                        </td>
                        <td className="text-right font-mono font-bold">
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
                        <td className="text-right font-mono text-rose-700">
                          {formatINR(b.credit_loss, 2)}
                        </td>
                        <td className="text-right font-mono text-amber-700">
                          {formatINR(b.mark_to_market_loss, 2)}
                        </td>
                        <td className="text-center">
                          <StatusBadge status={b.final_status} />
                        </td>
                        <td className="text-center">
                          <button
                            onClick={() => onNavigateToBank(b.bank_id)}
                            className="px-2 py-0.5 rounded text-[11px] font-bold text-slate-700 hover:bg-slate-200 border border-slate-300 transition-colors"
                          >
                            Drill-Down
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {activeViewTab === 'loss-chart' && (
            <div className="inst-card p-5 space-y-3">
              <div className="flex items-center justify-between pb-2 border-b border-slate-200">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-800">
                  Loss Channel Decomposition
                </span>
                <span className="text-[10px] text-slate-500 font-mono">
                  AGGREGATE IMPACT BREAKDOWN
                </span>
              </div>
              <CapitalLossBreakdownChart
                creditLoss={parseFloat(result.system_summary.total_credit_loss)}
                realizedLoss={parseFloat(result.system_summary.total_realized_loss)}
                mtmLoss={parseFloat(result.system_summary.total_mark_to_market_loss)}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
};
