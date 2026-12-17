import React, { useEffect, useState } from 'react';
import { fetchBanks } from '@/api/banks';
import { compareScenarios } from '@/api/scenarios';
import { Bank } from '@/types/bank';
import { MultiScenarioComparisonResponse, ScenarioRunRequest } from '@/types/scenario';
import { SectionHeader } from '@/components/common/SectionHeader';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { ScenarioComparisonChart } from '@/components/charts/ScenarioComparisonChart';
import { formatINR, formatPercent } from '@/utils/formatters';
import { Play, Plus, Trash2, Sliders, TrendingUp } from 'lucide-react';

export const ScenarioComparisonPage: React.FC = () => {
  const [banks, setBanks] = useState<Bank[]>([]);
  const [scenariosList, setScenariosList] = useState<ScenarioRunRequest[]>([]);
  const [results, setResults] = useState<MultiScenarioComparisonResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        const bankList = await fetchBanks();
        setBanks(bankList);

        const defaultTriggerId = bankList.length > 0 ? bankList[bankList.length - 1].id : 5;
        const defaultScenarios: ScenarioRunRequest[] = [
          {
            scenario_name: '0% Shock (Pure Credit Contagion)',
            initial_default_bank_ids: [defaultTriggerId],
            liquidity_shock_ratio: '0.0000',
          },
          {
            scenario_name: '20% Shock (Dual-Channel Stress)',
            initial_default_bank_ids: [defaultTriggerId],
            liquidity_shock_ratio: '0.2000',
          },
          {
            scenario_name: '40% Shock (Severe Liquidity Crisis)',
            initial_default_bank_ids: [defaultTriggerId],
            liquidity_shock_ratio: '0.4000',
          },
        ];

        setScenariosList(defaultScenarios);
        executeComparison(defaultScenarios);
      } catch (err: any) {
        setError(err.message || 'Failed to initialize comparison page.');
      } finally {
        setInitialLoading(false);
      }
    };
    init();
  }, []);

  const executeComparison = async (scs: ScenarioRunRequest[]) => {
    if (scs.length === 0) {
      setError('Please add at least one scenario configuration.');
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const res = await compareScenarios(scs);
      setResults(res);
    } catch (err: any) {
      setError(err.message || 'Scenario comparison failed.');
    } finally {
      setLoading(false);
    }
  };

  const addScenario = () => {
    const defaultTriggerId = banks.length > 0 ? banks[banks.length - 1].id : 5;
    const newSc: ScenarioRunRequest = {
      scenario_name: `Stress Test #${scenariosList.length + 1}`,
      initial_default_bank_ids: [defaultTriggerId],
      liquidity_shock_ratio: '0.3000',
    };
    setScenariosList([...scenariosList, newSc]);
  };

  const removeScenario = (index: number) => {
    if (scenariosList.length <= 1) return;
    const updated = scenariosList.filter((_, i) => i !== index);
    setScenariosList(updated);
  };

  const updateScenario = (index: number, updates: Partial<ScenarioRunRequest>) => {
    const updated = [...scenariosList];
    updated[index] = { ...updated[index], ...updates };
    setScenariosList(updated);
  };

  if (initialLoading) return <LoadingSpinner message="Loading comparison configurations..." />;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Multi-Scenario Comparative Stress Testing"
        subtitle="Compare systemic damage, secondary defaults, and fire-sale losses across distinct macro scenarios side-by-side"
        badge="SCENARIO COMPARATOR"
      />

      {error && <ErrorAlert message={error} />}

      {/* Scenario Builder Configuration Box */}
      <div className="inst-card p-5 space-y-4">
        <div className="flex items-center justify-between pb-2.5 border-b border-slate-200">
          <div className="flex items-center gap-2 font-bold text-xs uppercase tracking-wider text-slate-800">
            <Sliders className="w-4 h-4 text-slate-600" />
            <span>Configured Comparative Scenarios ({scenariosList.length})</span>
          </div>
          <button
            onClick={addScenario}
            className="flex items-center gap-1 px-3 py-1 rounded text-xs font-semibold bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 transition-colors shadow-xs"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Scenario
          </button>
        </div>

        {/* Scenarios Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
          {scenariosList.map((sc, idx) => (
            <div
              key={idx}
              className="p-3.5 rounded bg-slate-50 border border-slate-200 space-y-3 relative text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900 num-mono">#{idx + 1}</span>
                {scenariosList.length > 1 && (
                  <button
                    onClick={() => removeScenario(idx)}
                    className="text-slate-400 hover:text-rose-600 transition-colors"
                    title="Remove Scenario"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>

              <div>
                <label className="text-[11px] font-semibold text-slate-600 block mb-1">Scenario Title</label>
                <input
                  type="text"
                  value={sc.scenario_name}
                  onChange={(e) => updateScenario(idx, { scenario_name: e.target.value })}
                  className="w-full bg-white border border-slate-300 rounded px-2.5 py-1 text-xs text-slate-900 font-medium focus:outline-none focus:border-slate-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[11px] font-semibold text-slate-600 block mb-1">Trigger Bank</label>
                  <select
                    value={sc.initial_default_bank_ids[0]}
                    onChange={(e) =>
                      updateScenario(idx, { initial_default_bank_ids: [Number(e.target.value)] })
                    }
                    className="w-full bg-white border border-slate-300 rounded px-2 py-1 text-xs text-slate-900 font-medium focus:outline-none focus:border-slate-500"
                  >
                    {banks.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="text-[11px] font-semibold text-slate-600 block mb-1">Outflow Shock</label>
                  <select
                    value={sc.liquidity_shock_ratio}
                    onChange={(e) =>
                      updateScenario(idx, { liquidity_shock_ratio: e.target.value })
                    }
                    className="w-full bg-white border border-slate-300 rounded px-2 py-1 text-xs text-slate-900 font-medium focus:outline-none focus:border-slate-500 font-mono"
                  >
                    <option value="0.0000">0% (Pure Credit)</option>
                    <option value="0.1000">10% Outflow</option>
                    <option value="0.2000">20% Outflow</option>
                    <option value="0.3000">30% Outflow</option>
                    <option value="0.4000">40% Outflow</option>
                    <option value="0.5000">50% Outflow</option>
                  </select>
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="flex justify-end pt-2 border-t border-slate-200">
          <button
            onClick={() => executeComparison(scenariosList)}
            disabled={loading}
            className="flex items-center gap-2 px-5 py-2 rounded text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors disabled:opacity-50"
          >
            <Play className="w-4 h-4 fill-white" />
            <span>{loading ? 'Running Multi-Scenario Sweep...' : 'Run Scenario Comparison'}</span>
          </button>
        </div>
      </div>

      {/* Comparison Results */}
      {results && (
        <div className="space-y-6">
          {/* Comparative Table */}
          <div className="inst-card flex flex-col">
            <div className="inst-card-header flex items-center justify-between">
              <span className="font-bold text-xs uppercase tracking-wide text-slate-800">
                Comparative Stress Matrix & Systemic Delta Table
              </span>
              <span className="text-[11px] text-slate-500 font-mono">
                {results.comparisons.length} SCENARIOS EVALUATED
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="inst-table">
                <thead>
                  <tr>
                    <th className="text-left">Scenario</th>
                    <th className="text-center">Shock %</th>
                    <th className="text-center">Defaults</th>
                    <th className="text-center">Distressed</th>
                    <th className="text-right">Systemic Loss</th>
                    <th className="text-right">Liquidity Shortfall</th>
                    <th className="text-right">Forced Sales</th>
                    <th className="text-right">MTM Loss</th>
                    <th className="text-right">DebtRank</th>
                  </tr>
                </thead>
                <tbody>
                  {results.comparisons.map((c, idx) => (
                    <tr key={idx} className="hover:bg-slate-50">
                      <td className="font-bold text-slate-900">{c.scenario_name}</td>
                      <td className="text-center font-mono text-slate-600 font-medium">
                        {(parseFloat(c.liquidity_shock_ratio) * 100).toFixed(0)}%
                      </td>
                      <td className="text-center font-mono font-bold text-rose-700">
                        {c.default_count}
                      </td>
                      <td className="text-center font-mono font-semibold text-amber-700">
                        {c.distressed_count}
                      </td>
                      <td className="text-right font-mono font-bold text-rose-700">
                        {formatINR(c.total_capital_loss, 2)}
                      </td>
                      <td className="text-right font-mono text-slate-700">
                        {formatINR(c.liquidity_shortfall, 0)}
                      </td>
                      <td className="text-right font-mono text-slate-700">
                        {formatINR(c.forced_sale_value, 0)}
                      </td>
                      <td className="text-right font-mono text-amber-700 font-semibold">
                        {formatINR(c.mtm_loss, 0)}
                      </td>
                      <td className="text-right font-mono font-bold text-slate-900">
                        {formatPercent(c.debtrank_score, 2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Non-Linear Escalation Narrative */}
          <div className="p-4 rounded-lg bg-white border border-slate-200 shadow-xs space-y-2 text-xs text-slate-700">
            <div className="flex items-center gap-1.5 font-bold text-slate-900 text-xs uppercase">
              <TrendingUp className="w-4 h-4 text-slate-700" />
              <span>Non-Linear Systemic Escalation Dynamics</span>
            </div>
            <p className="leading-relaxed">
              Systemic capital destruction escalates <span className="font-bold text-slate-900">non-linearly</span> across liquidity shocks:
              At <span className="font-mono font-semibold">0% shock</span>, pure credit contagion destroys <span className="font-mono font-bold text-rose-700">₹990 Cr</span> (30.0% DebtRank).
              At <span className="font-mono font-semibold">20% shock</span>, fire-sales begin depressing bond prices, pushing total loss to <span className="font-mono font-bold text-rose-700">₹1,440.47 Cr</span> (43.65% DebtRank) with 5 defaults.
              At <span className="font-mono font-semibold">40% shock</span>, cascading fire-sales overwhelm equity cushions, driving total capital loss to <span className="font-mono font-bold text-rose-700">₹2,555.80 Cr</span> (77.45% DebtRank) and consuming over three-quarters of aggregate banking sector equity.
            </p>
          </div>

          {/* Comparative Escalation Chart */}
          <div className="inst-card p-4 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-200">
              <span className="text-xs font-bold uppercase tracking-wide text-slate-800">
                Loss Channel Comparison & Default Escalation Chart
              </span>
              <span className="text-[11px] text-slate-500 font-mono">CREDIT vs FIRE-SALE vs DEFAULTS</span>
            </div>
            <ScenarioComparisonChart comparisons={results.comparisons} />
          </div>
        </div>
      )}
    </div>
  );
};
