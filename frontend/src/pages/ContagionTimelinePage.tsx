import React, { useEffect, useState } from 'react';
import { fetchBanks } from '@/api/banks';
import { runScenario } from '@/api/scenarios';
import { Bank } from '@/types/bank';
import { UnifiedScenarioResponse } from '@/types/scenario';
import { SectionHeader } from '@/components/common/SectionHeader';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { ContagionTimelineView } from '@/components/timeline/ContagionTimelineView';
import { formatINR } from '@/utils/formatters';
import { Clock, Play } from 'lucide-react';

export const ContagionTimelinePage: React.FC = () => {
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
        executeTimeline(defaultId, 20);
      } catch (err: any) {
        setError(err.message || 'Failed to initialize timeline.');
      } finally {
        setInitialLoading(false);
      }
    };
    init();
  }, []);

  const executeTimeline = async (triggerId: number, shockPct: number) => {
    setLoading(true);
    setError(null);
    try {
      const payload = {
        scenario_name: 'Macroprudential Contagion Event Audit Stream',
        initial_default_bank_ids: [triggerId],
        liquidity_shock_ratio: (shockPct / 100).toFixed(4),
      };
      const res = await runScenario(payload);
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Failed to load timeline events.');
    } finally {
      setLoading(false);
    }
  };

  if (initialLoading) return <LoadingSpinner message="Loading contagion event audit stream..." />;

  const triggerBank = banks.find((b) => b.id === selectedBankId);

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Dedicated Contagion Event Stream & Audit Trail"
        subtitle="Chronological forensic event sequencer detailing counterparty loss write-downs, liquidity shortfalls, forced sales, price depreciations, and MTM cascades"
        badge="STEP-BY-STEP AUDIT"
      />

      {error && <ErrorAlert message={error} />}

      {/* Scenario Control Bar */}
      <div className="inst-card p-4 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
          <div>
            <label className="text-slate-700 font-semibold block mb-1">
              Trigger Institution:
            </label>
            <select
              value={selectedBankId}
              onChange={(e) => setSelectedBankId(Number(e.target.value))}
              className="w-full bg-white border border-slate-300 rounded px-2.5 py-1.5 text-slate-900 font-semibold focus:outline-none focus:border-slate-500 shadow-xs"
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
              <span className="text-slate-700">Liquidity Stress Context:</span>
              <span className="font-mono text-amber-700 font-bold">{liquidityShock}% Outflow</span>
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
          </div>

          <div className="flex items-end">
            <button
              onClick={() => executeTimeline(selectedBankId, liquidityShock)}
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 py-1.5 px-4 rounded text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5 fill-white" />
              <span>{loading ? 'Re-running Sequence...' : 'Update Audit Stream'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Timeline Stream */}
      {result && (
        <div className="inst-card p-5 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-200">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-slate-700" />
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-800">
                Sequenced Event Audit Trail ({result.timeline.length} Events)
              </h3>
            </div>
            {triggerBank && (
              <span className="text-xs font-mono text-slate-600">
                INITIAL TRIGGER: <span className="font-bold text-slate-900">{triggerBank.name}</span> • TOTAL LOSS: <span className="font-bold text-rose-700">{formatINR(result.system_summary.total_capital_loss, 2)}</span>
              </span>
            )}
          </div>

          <ContagionTimelineView events={result.timeline} />
        </div>
      )}
    </div>
  );
};
