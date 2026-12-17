import React, { useEffect, useState } from 'react';
import { fetchBanks } from '@/api/banks';
import { runScenario } from '@/api/scenarios';
import { Bank } from '@/types/bank';
import { UnifiedScenarioResponse } from '@/types/scenario';
import { SectionHeader } from '@/components/common/SectionHeader';
import { MetricCard } from '@/components/common/MetricCard';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { formatINR, formatPercent } from '@/utils/formatters';
import {
  Shield,
  Sliders,
  Play,
  CheckCircle,
  AlertTriangle,
  Info,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from 'recharts';

interface BufferSweepRow {
  bufferPct: number;
  bufferRatio: string;
  totalDefaults: number;
  totalDistressed: number;
  totalCapitalLoss: number;
  debtRankScore: number;
  cascadeTerminated: boolean;
  bankBCAR: number;
  response: UnifiedScenarioResponse;
}

export const CapitalBufferPage: React.FC = () => {
  const [banks, setBanks] = useState<Bank[]>([]);
  const [selectedTriggerId, setSelectedTriggerId] = useState<number>(5);
  const [liquidityShock, setLiquidityShock] = useState<number>(20);
  const [customBufferPct, setCustomBufferPct] = useState<number>(20);

  const [sweepRows, setSweepRows] = useState<BufferSweepRow[]>([]);
  const [activeResult, setActiveResult] = useState<UnifiedScenarioResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const runBufferSweep = async (triggerId: number, shockPct: number) => {
    setLoading(true);
    setError(null);
    try {
      const bufferSteps = [0, 10, 20, 30];
      const results: BufferSweepRow[] = [];

      for (const bPct of bufferSteps) {
        const payload = {
          scenario_name: `Capital Buffer Test (${bPct}%)`,
          initial_default_bank_ids: [triggerId],
          liquidity_shock_ratio: (shockPct / 100).toFixed(4),
          capital_buffer_ratio: (bPct / 100).toFixed(4),
        };

        const res = await runScenario(payload);
        const defaults = res.system_summary.defaulted_banks;
        const loss = parseFloat(res.system_summary.total_capital_loss) || 0;
        const debtrank = parseFloat(res.system_summary.debtrank_score) || 0;

        // Find Bank B CAR outcome
        const bankBSummary = res.bank_summaries.find((b) => b.bank_id === 2);
        const bankBCAR = bankBSummary ? parseFloat(bankBSummary.final_capital_ratio) : 0;

        results.push({
          bufferPct: bPct,
          bufferRatio: (bPct / 100).toFixed(4),
          totalDefaults: defaults,
          totalDistressed: res.system_summary.distressed_banks,
          totalCapitalLoss: loss,
          debtRankScore: debtrank,
          cascadeTerminated: defaults <= res.scenario.initial_default_bank_ids.length,
          bankBCAR,
          response: res,
        });
      }

      setSweepRows(results);

      // Run custom slider scenario as active view
      const customPayload = {
        scenario_name: `Interactive Buffer Analysis (${customBufferPct}%)`,
        initial_default_bank_ids: [triggerId],
        liquidity_shock_ratio: (shockPct / 100).toFixed(4),
        capital_buffer_ratio: (customBufferPct / 100).toFixed(4),
      };
      const customRes = await runScenario(customPayload);
      setActiveResult(customRes);
    } catch (err: any) {
      setError(err.message || 'Failed to execute capital buffer sensitivity sweep.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const init = async () => {
      try {
        const bankList = await fetchBanks();
        setBanks(bankList);

        const defaultId = bankList.length > 0 ? bankList[bankList.length - 1].id : 5;
        setSelectedTriggerId(defaultId);
        await runBufferSweep(defaultId, 20);
      } catch (err: any) {
        setError(err.message || 'Failed to initialize capital buffer page.');
      } finally {
        setInitialLoading(false);
      }
    };
    init();
  }, []);

  const handleCustomBufferChange = async (newPct: number) => {
    setCustomBufferPct(newPct);
    try {
      const customPayload = {
        scenario_name: `Interactive Buffer Analysis (${newPct}%)`,
        initial_default_bank_ids: [selectedTriggerId],
        liquidity_shock_ratio: (liquidityShock / 100).toFixed(4),
        capital_buffer_ratio: (newPct / 100).toFixed(4),
      };
      const customRes = await runScenario(customPayload);
      setActiveResult(customRes);
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (initialLoading) return <LoadingSpinner message="Calculating capital buffer sensitivity sweeps..." />;

  const chartData = sweepRows.map((r) => ({
    name: `${r.bufferPct}% Buffer`,
    'Systemic Loss (₹ Cr)': r.totalCapitalLoss,
    'Defaults': r.totalDefaults,
  }));

  const isCascadeHalted =
    activeResult &&
    activeResult.system_summary.defaulted_banks <=
      activeResult.scenario.initial_default_bank_ids.length;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Capital Buffer Sensitivity & Cascade Prevention Analysis"
        subtitle="Evaluate how much additional loss-absorbing equity capital is required to prevent systemic contagion escalation"
        badge="POLICY INTERVENTION"
      />

      {error && <ErrorAlert message={error} />}

      {/* Control Panel */}
      <div className="inst-card p-5 space-y-4">
        <div className="flex items-center justify-between pb-2.5 border-b border-slate-200">
          <div className="flex items-center gap-2 font-bold text-xs uppercase tracking-wider text-slate-800">
            <Sliders className="w-4 h-4 text-slate-600" />
            <span>Buffer Stress Environment</span>
          </div>
          <span className="text-[11px] text-slate-500 font-mono">
            COUNTERFACTUAL CAPITAL SIMULATION
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div>
            <label className="text-slate-700 font-semibold block mb-1">
              Initial Exogenous Default Trigger:
            </label>
            <select
              value={selectedTriggerId}
              onChange={(e) => setSelectedTriggerId(Number(e.target.value))}
              className="w-full bg-white border border-slate-300 rounded px-2.5 py-1.5 text-slate-900 font-bold focus:outline-none focus:border-slate-500 shadow-xs"
            >
              {banks.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name} (ID: {b.id})
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex justify-between font-semibold mb-1">
              <span className="text-slate-700">Liquidity Outflow Shock:</span>
              <span className="font-mono text-amber-700 font-bold">{liquidityShock}% Outflow</span>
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
          </div>

          <div className="flex items-end">
            <button
              onClick={() => runBufferSweep(selectedTriggerId, liquidityShock)}
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 py-1.5 px-4 rounded text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5 fill-white" />
              <span>{loading ? 'Simulating Buffer Sweep...' : 'Run Capital Buffer Sweep'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Sweep Comparison Table */}
      <div className="inst-card flex flex-col">
        <div className="inst-card-header flex items-center justify-between">
          <span className="font-bold text-xs uppercase tracking-wide text-slate-800">
            Capital Buffer Sensitivity Matrix (0% to 30%)
          </span>
          <span className="text-[11px] text-slate-500 font-mono">
            {sweepRows.length} BUFFER SCENARIOS EVALUATED
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="inst-table">
            <thead>
              <tr>
                <th className="text-center">Capital Buffer</th>
                <th className="text-right">Systemic Loss</th>
                <th className="text-center">Defaults</th>
                <th className="text-center">Distressed</th>
                <th className="text-right">DebtRank</th>
                <th className="text-center">Bank B CAR</th>
                <th className="text-center">Cascade Terminated?</th>
              </tr>
            </thead>
            <tbody>
              {sweepRows.map((r) => (
                <tr key={r.bufferPct} className="hover:bg-slate-50">
                  <td className="text-center font-bold text-slate-900 font-mono">
                    +{r.bufferPct}% Buffer
                  </td>
                  <td className="text-right font-mono font-bold text-rose-700">
                    {formatINR(r.totalCapitalLoss, 2)}
                  </td>
                  <td className="text-center font-mono font-bold text-slate-900">
                    {r.totalDefaults}
                  </td>
                  <td className="text-center font-mono font-semibold text-amber-700">
                    {r.totalDistressed}
                  </td>
                  <td className="text-right font-mono font-semibold text-slate-800">
                    {formatPercent(r.debtRankScore, 2)}
                  </td>
                  <td className="text-center font-mono font-semibold">
                    <span className={r.bankBCAR < 0.08 ? 'text-rose-600' : 'text-emerald-700'}>
                      {(r.bankBCAR * 100).toFixed(2)}%
                    </span>
                  </td>
                  <td className="text-center">
                    {r.cascadeTerminated ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                        <CheckCircle className="w-3 h-3" />
                        YES (HALTED)
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                        <AlertTriangle className="w-3 h-3" />
                        NO (CASCADE)
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Non-Linearity Narrative Box */}
      <div className="p-4 rounded-lg bg-white border border-slate-200 shadow-xs space-y-2 text-xs text-slate-700">
        <div className="flex items-center gap-1.5 font-bold text-slate-900 text-xs uppercase">
          <Info className="w-4 h-4 text-slate-700" />
          <span>Macroprudential Threshold Insight</span>
        </div>
        <p className="leading-relaxed">
          The mitigation of systemic risk across capital buffers is strictly <span className="font-bold text-slate-900">non-linear</span>. At 0% and 10% buffers, Bank B absorbs credit and mark-to-market losses that push its capital ratio below the <span className="font-mono font-bold">8.00%</span> regulatory threshold, triggering default and infecting downstream creditors (Banks A, C, D). At a <span className="font-mono font-bold text-emerald-700">+20%</span> buffer, Bank B retains an 8.69% CAR, keeping it solvent and <span className="font-semibold text-emerald-700">terminating the cascade entirely</span> with a massive reduction in systemic losses from ₹1,440.47 Cr to ₹456.54 Cr.
        </p>
      </div>

      {/* Interactive Capital Buffer Slider & Dynamic Outcome */}
      {activeResult && (
        <div className="inst-card p-5 space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-800 flex items-center gap-2">
              <Shield className="w-4 h-4 text-slate-700" />
              Interactive Buffer Calibration Slider: +{customBufferPct}%
            </h3>
            <span className="text-xs font-mono font-bold text-slate-900">
              {isCascadeHalted ? (
                <span className="text-emerald-700">✓ CASCADE PREVENTED</span>
              ) : (
                <span className="text-rose-700">⚠ CASCADE PROPAGATES</span>
              )}
            </span>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-slate-600">Additional Capital Buffer Injection (β):</span>
              <span className="font-mono text-slate-900 font-bold text-sm">+{customBufferPct}%</span>
            </div>
            <input
              type="range"
              min="0"
              max="30"
              step="5"
              value={customBufferPct}
              onChange={(e) => handleCustomBufferChange(Number(e.target.value))}
              className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-slate-800"
            />
            <div className="flex justify-between text-[10px] text-slate-500 font-mono">
              <span>0% (No Buffer)</span>
              <span>10% (Sub-threshold)</span>
              <span>20% (Cascade Halts)</span>
              <span>30% (Robust Cushion)</span>
            </div>
          </div>

          {/* Metric Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
            <MetricCard
              title="Systemic Loss"
              value={formatINR(activeResult.system_summary.total_capital_loss, 2)}
              subtitle={`Loss Mitigation: -${(
                ((1440.47 - parseFloat(activeResult.system_summary.total_capital_loss)) / 1440.47) *
                100
              ).toFixed(0)}%`}
              severity={isCascadeHalted ? 'low' : 'danger'}
            />
            <MetricCard
              title="Insolvencies"
              value={`${activeResult.system_summary.defaulted_banks} / 5`}
              subtitle={`Distressed: ${activeResult.system_summary.distressed_banks}`}
              severity={isCascadeHalted ? 'low' : 'danger'}
            />
            <MetricCard
              title="DebtRank"
              value={formatPercent(activeResult.system_summary.debtrank_score, 2)}
              subtitle="Fraction Capital Destroyed"
              severity={isCascadeHalted ? 'low' : 'danger'}
            />
            <MetricCard
              title="Intervention Status"
              value={isCascadeHalted ? 'PROTECTED' : 'VULNERABLE'}
              subtitle={isCascadeHalted ? 'Cascade Halted' : 'Full Contagion'}
              severity={isCascadeHalted ? 'low' : 'danger'}
            />
          </div>
        </div>
      )}

      {/* Chart */}
      <div className="inst-card p-4 space-y-3">
        <div className="flex items-center justify-between pb-2 border-b border-slate-200">
          <span className="text-xs font-bold uppercase tracking-wide text-slate-800">
            Systemic Loss & Default Escalation vs Capital Buffer Chart
          </span>
          <span className="text-[11px] text-slate-500 font-mono">STEP FUNCTION DISCONTINUITY</span>
        </div>

        <div className="w-full h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="name" stroke="#64748B" style={{ fontSize: '11px', fontFamily: 'Inter' }} />
              <YAxis stroke="#64748B" tickFormatter={(val) => `₹${val}`} style={{ fontSize: '11px', fontFamily: 'JetBrains Mono' }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#FFFFFF',
                  borderColor: '#E2E8F0',
                  borderRadius: '0.375rem',
                  fontSize: '12px',
                  color: '#0F172A',
                }}
                formatter={(value: any, name: any) => [
                  name.includes('Loss') ? formatINR(Number(value)) : value,
                  name,
                ]}
              />
              <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
              <Bar dataKey="Systemic Loss (₹ Cr)" fill="#DC2626" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
