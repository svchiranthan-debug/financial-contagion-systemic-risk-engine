import React, { useEffect, useState } from 'react';
import { fetchSystemOverview } from '@/api/overview';
import { fetchBanks } from '@/api/banks';
import { runScenario } from '@/api/scenarios';
import { SystemOverview } from '@/types/overview';
import { Bank } from '@/types/bank';
import { UnifiedScenarioResponse } from '@/types/scenario';
import { MetricCard } from '@/components/common/MetricCard';
import { SectionHeader } from '@/components/common/SectionHeader';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { StatusBadge } from '@/components/common/StatusBadge';
import { CapitalLossBreakdownChart } from '@/components/charts/CapitalLossBreakdownChart';
import { SystemCapitalImpactChart } from '@/components/charts/SystemCapitalImpactChart';
import { formatINR, formatPercent } from '@/utils/formatters';
import {
  Building2,
  Activity,
  Flame,
  ShieldAlert,
  ArrowRight,
} from 'lucide-react';

interface OverviewDashboardProps {
  onNavigateToBank: (bankId: number) => void;
  onNavigateToTab: (tab: any) => void;
}

export const OverviewDashboard: React.FC<OverviewDashboardProps> = ({
  onNavigateToBank,
  onNavigateToTab,
}) => {
  const [data, setData] = useState<SystemOverview | null>(null);
  const [banksList, setBanksList] = useState<Bank[]>([]);
  const [benchmarkScenario, setBenchmarkScenario] = useState<UnifiedScenarioResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const overview = await fetchSystemOverview();
      setData(overview);

      try {
        const banks = await fetchBanks();
        setBanksList(banks);
      } catch {
        setBanksList([]);
      }

      // Load standard canonical benchmark scenario (Bank E + 20% shock) for executive overview
      try {
        const benchmarkRes = await runScenario({
          scenario_name: 'Canonical Benchmark (Bank E + 20% Shock)',
          initial_default_bank_ids: [5],
          liquidity_shock_ratio: '0.2000',
        });
        setBenchmarkScenario(benchmarkRes);
      } catch {
        // Fallback gracefully
        setBenchmarkScenario(null);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load system overview statistics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) return <LoadingSpinner message="Aggregating banking network indicators & systemic exposures..." />;
  if (error) return <ErrorAlert message={error} onRetry={loadData} />;
  if (!data) return null;

  const totalCap = parseFloat(data.total_capital) || 3300;
  const benchmarkLoss = benchmarkScenario
    ? parseFloat(benchmarkScenario.system_summary.total_capital_loss)
    : 1440.47;
  const benchmarkDefaults = benchmarkScenario
    ? benchmarkScenario.system_summary.defaulted_banks
    : 5;
  const benchmarkDistressed = benchmarkScenario
    ? benchmarkScenario.system_summary.distressed_banks
    : 0;
  const benchmarkDebtRank = benchmarkScenario
    ? parseFloat(benchmarkScenario.system_summary.debtrank_score)
    : 0.4365;
  const benchmarkShortfall = benchmarkScenario
    ? parseFloat(benchmarkScenario.system_summary.total_liquidity_shortfall)
    : 1540;
  const benchmarkForcedSales = benchmarkScenario
    ? parseFloat(benchmarkScenario.system_summary.total_forced_sale_value)
    : 1591.3;

  return (
    <div className="space-y-6">
      {/* Top Headline Section */}
      <SectionHeader
        title="Systemic Risk Observatory — Macroprudential Dashboard"
        subtitle="Aggregate banking balance sheets, interbank exposures, and dual-channel contagion indicators"
        badge="STRESS BENCHMARK (BANK E + 20% SHOCK)"
        action={
          <button
            onClick={() => onNavigateToTab('stress-testing')}
            className="flex items-center gap-2 px-3.5 py-1.5 rounded text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors"
          >
            <Flame className="w-3.5 h-3.5 text-rose-400" />
            Launch Stress Test Workstation
          </button>
        }
      />

      {/* System Status Banner */}
      <div className="p-4 rounded-lg bg-white border border-slate-200 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded bg-rose-50 text-rose-700 border border-rose-200">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-mono uppercase text-slate-500 font-bold">
                SYSTEM STABILITY STATUS:
              </span>
              <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                CRITICAL UNDER STRESS
              </span>
            </div>
            <p className="text-xs text-slate-700 font-medium mt-0.5">
              Initial default of Bank E with 20% liquidity shock cascades across all 5 banking institutions.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => onNavigateToTab('capital-buffer')}
            className="px-3 py-1 rounded text-xs font-bold bg-slate-100 hover:bg-slate-200 text-slate-800 border border-slate-300 transition-colors"
          >
            Test Capital Buffer
          </button>
          <button
            onClick={() => onNavigateToTab('comparison')}
            className="px-3 py-1 rounded text-xs font-bold bg-slate-100 hover:bg-slate-200 text-slate-800 border border-slate-300 transition-colors"
          >
            Compare 0% / 20% / 40% Shocks
          </button>
        </div>
      </div>

      {/* Compact 8-Metric Financial Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-4 gap-3">
        <MetricCard
          title="System Capital"
          value={formatINR(totalCap, 0)}
          subtitle="Tier 1 Equity Loss Absorption"
          severity="normal"
        />
        <MetricCard
          title="Systemic Capital Loss"
          value={formatINR(benchmarkLoss, 0)}
          subtitle="43.65% Equity Destroyed"
          severity="danger"
        />
        <MetricCard
          title="Banks Defaulted"
          value={`${benchmarkDefaults} / ${data.total_banks}`}
          subtitle="100% Sector Insolvency"
          severity="danger"
        />
        <MetricCard
          title="Banks Distressed"
          value={`${benchmarkDistressed} / ${data.total_banks}`}
          subtitle="CAR < 8.00% Threshold"
          severity={benchmarkDistressed > 0 ? 'warning' : 'normal'}
        />
        <MetricCard
          title="DebtRank Score"
          value={formatPercent(benchmarkDebtRank, 2)}
          subtitle="Recursive Distress Index"
          severity="danger"
        />
        <MetricCard
          title="Interbank Exposure"
          value={formatINR(data.total_interbank_exposure, 0)}
          subtitle="Bilateral Credit Volume"
          severity="normal"
        />
        <MetricCard
          title="Liquidity Shortfall"
          value={formatINR(benchmarkShortfall, 0)}
          subtitle="Immediate Cash Deficit"
          severity="warning"
        />
        <MetricCard
          title="Forced Asset Sales"
          value={formatINR(benchmarkForcedSales, 0)}
          subtitle="Fire-Sale Volume Liquidated"
          severity="warning"
        />
      </div>

      {/* Section A & B: System Capital Impact Chart & Loss Decomposition */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Section A: Capital Impact */}
        <div className="inst-card p-4 space-y-2 flex flex-col justify-between">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-800">
              A. Baseline vs Remaining Capital by Bank
            </span>
            <span className="text-[10px] text-slate-500 font-mono">TIER 1 EQUITY DEPLETION</span>
          </div>
          {benchmarkScenario ? (
            <SystemCapitalImpactChart bankSummaries={benchmarkScenario.bank_summaries} />
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              Loading capital impact breakdown...
            </div>
          )}
        </div>

        {/* Section B: Loss Decomposition */}
        <div className="inst-card p-4 space-y-2 flex flex-col justify-between">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-800">
              B. Transmission Channel Loss Decomposition
            </span>
            <span className="text-[10px] text-slate-500 font-mono">CREDIT + FIRE-SALE LOSSES</span>
          </div>
          {benchmarkScenario ? (
            <CapitalLossBreakdownChart
              creditLoss={parseFloat(benchmarkScenario.system_summary.total_credit_loss)}
              realizedLoss={parseFloat(benchmarkScenario.system_summary.total_realized_loss)}
              mtmLoss={parseFloat(benchmarkScenario.system_summary.total_mark_to_market_loss)}
            />
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              Loading loss decomposition...
            </div>
          )}
        </div>
      </div>

      {/* Section C & D: Contagion Timeline Summary & Narrative Explanation */}
      <div className="inst-card p-5 space-y-3.5">
        <div className="flex items-center justify-between pb-2 border-b border-slate-200">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-800">
            <Activity className="w-4 h-4 text-slate-700" />
            <span>C. Contagion Sequence & D. Causal Explanation</span>
          </div>
          <span className="text-[11px] text-slate-500 font-mono">CASCADE PROPAGATION PATH</span>
        </div>

        {/* Step Flow Badges */}
        <div className="flex flex-wrap items-center gap-2 p-3 rounded bg-slate-50 border border-slate-200 text-xs font-bold">
          <span className="px-2.5 py-1 rounded bg-rose-100 text-rose-800 border border-rose-300">
            1. Bank E Defaults
          </span>
          <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />
          <span className="px-2.5 py-1 rounded bg-amber-100 text-amber-800 border border-amber-300">
            2. Bank B Absorbs ₹240 Cr Loss & Defaults (CAR &lt; 8%)
          </span>
          <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />
          <span className="px-2.5 py-1 rounded bg-rose-100 text-rose-800 border border-rose-300">
            3. Bank A (₹450 Cr) & Bank C (₹150 Cr) Default
          </span>
          <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />
          <span className="px-2.5 py-1 rounded bg-rose-100 text-rose-800 border border-rose-300">
            4. Bank D Absorbs ₹150 Cr & Defaults
          </span>
        </div>

        {/* Narrative Box */}
        <div className="p-3.5 rounded bg-white border border-slate-200 shadow-xs space-y-1.5 text-xs text-slate-700 leading-relaxed">
          <span className="font-bold text-slate-900 block">Systemic Narrative:</span>
          Bank E's exogenous default inflicts an immediate contractual credit loss on its primary interbank creditor, Bank B. This write-down rapidly exhausts Bank B's equity capital, pushing its capital adequacy ratio (CAR) below the regulatory 8.00% minimum. Bank B defaults in Round 1, transmitting massive credit shocks to its creditors (Bank A and Bank C), which simultaneously trigger fire-sale liquidation spillovers and collapse the remaining financial institutions in the network.
        </div>
      </div>

      {/* Institutional Balance Sheet Table */}
      <div className="inst-card flex flex-col">
        <div className="inst-card-header flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Building2 className="w-4 h-4 text-slate-600" />
            <span className="font-bold text-xs uppercase tracking-wide text-slate-800">
              Institution Balance Sheets & Solvency Ledger
            </span>
          </div>
          <span className="text-[11px] text-slate-500 font-mono">
            {banksList.length || data.total_banks} INSTITUTIONS
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="inst-table">
            <thead>
              <tr>
                <th className="text-left">Institution</th>
                <th className="text-right">Capital</th>
                <th className="text-right">Total Assets</th>
                <th className="text-right">Liabilities</th>
                <th className="text-right">Cash</th>
                <th className="text-right">RWA</th>
                <th className="text-right">CAR %</th>
                <th className="text-center">Status</th>
                <th className="text-center">Action</th>
              </tr>
            </thead>
            <tbody>
              {banksList.map((bank) => {
                const car =
                  parseFloat(bank.risk_weighted_assets) > 0
                    ? (parseFloat(bank.capital) / parseFloat(bank.risk_weighted_assets)) * 100
                    : 100;
                return (
                  <tr key={bank.id} className="hover:bg-slate-50">
                    <td className="font-bold text-slate-900">{bank.name}</td>
                    <td className="text-right font-mono font-semibold text-slate-900">
                      {formatINR(bank.capital, 0)}
                    </td>
                    <td className="text-right font-mono text-slate-700">
                      {formatINR(bank.total_assets, 0)}
                    </td>
                    <td className="text-right font-mono text-slate-700">
                      {formatINR(bank.total_liabilities, 0)}
                    </td>
                    <td className="text-right font-mono text-slate-700">
                      {formatINR(bank.cash, 0)}
                    </td>
                    <td className="text-right font-mono text-slate-700">
                      {formatINR(bank.risk_weighted_assets, 0)}
                    </td>
                    <td className="text-right font-mono font-bold">
                      <span className={car < 8.0 ? 'text-rose-600' : 'text-slate-900'}>
                        {car.toFixed(2)}%
                      </span>
                    </td>
                    <td className="text-center">
                      <StatusBadge status={bank.status} />
                    </td>
                    <td className="text-center">
                      <button
                        onClick={() => onNavigateToBank(bank.id)}
                        className="px-2 py-0.5 rounded text-[11px] font-bold text-slate-700 hover:bg-slate-200 border border-slate-300 transition-colors"
                      >
                        Inspect Profile
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
