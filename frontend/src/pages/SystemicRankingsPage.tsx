import React, { useEffect, useState } from 'react';
import { fetchSystemicRankings } from '@/api/analytics';
import { SystemicRankingsResponse } from '@/types/ranking';
import { SectionHeader } from '@/components/common/SectionHeader';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { Sliders, Flame, Share2, PieChart, Scale } from 'lucide-react';

interface SystemicRankingsPageProps {
  onNavigateToBank: (bankId: number) => void;
}

export const SystemicRankingsPage: React.FC<SystemicRankingsPageProps> = ({
  onNavigateToBank,
}) => {
  const [rankings, setRankings] = useState<SystemicRankingsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [liquidityShock, setLiquidityShock] = useState<string>('0.0000');

  const loadRankings = async (shock: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchSystemicRankings(shock);
      setRankings(res);
    } catch (err: any) {
      setError(err.message || 'Failed to load systemic rankings.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRankings(liquidityShock);
  }, [liquidityShock]);

  if (loading) return <LoadingSpinner message="Calculating multi-dimensional institutional rankings..." />;
  if (error) return <ErrorAlert message={error} onRetry={() => loadRankings(liquidityShock)} />;
  if (!rankings) return null;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Systemic Importance & Institutional Risk Rankings"
        subtitle="Rank institutions by scenario-simulated systemic failure impact (DebtRank), network centrality (PageRank), and exposure concentration"
        badge="MACROPRUDENTIAL RANKINGS"
        action={
          <div className="flex items-center gap-2 bg-white px-3 py-1 rounded border border-slate-300 text-xs shadow-xs">
            <Sliders className="w-3.5 h-3.5 text-slate-500" />
            <span className="text-slate-700 font-medium">Liquidity Stress Context:</span>
            <select
              value={liquidityShock}
              onChange={(e) => setLiquidityShock(e.target.value)}
              className="bg-white border border-slate-300 rounded px-2 py-0.5 text-xs text-slate-900 font-mono font-medium"
            >
              <option value="0.0000">0% (Pure Credit)</option>
              <option value="0.1000">10% Outflow Stress</option>
              <option value="0.2000">20% Outflow Stress</option>
              <option value="0.3000">30% Outflow Stress</option>
              <option value="0.4000">40% Outflow Stress</option>
            </select>
          </div>
        }
      />

      {/* Educational Explanation Banner: Graph Centrality vs Scenario-Based Systemic Impact */}
      <div className="p-4 rounded-lg bg-white border border-slate-200 shadow-xs space-y-2 text-xs text-slate-700">
        <div className="flex items-center gap-2 font-bold text-slate-900 uppercase text-xs">
          <Scale className="w-4 h-4 text-slate-700" />
          <span>Financial Insight: Graph Centrality vs Scenario-Based Systemic Impact</span>
        </div>
        <p className="leading-relaxed">
          <span className="font-semibold text-slate-900">Network Centrality (PageRank)</span> measures topological connectedness and volume intermediation in the static credit graph. In contrast, <span className="font-semibold text-slate-900">Scenario-Based Systemic Impact (DebtRank)</span> directly simulates the destruction of bank capital when an institution defaults, capturing non-linear threshold breaches (CAR &lt; 8.00%), asset fire-sales, and recursive cascade dynamics. An institution can be moderately central in graph topology but catastrophic in systemic impact if its failure breaches a key solvency threshold.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Dimension 1: Failure Impact Ranking */}
        <div className="inst-card p-4 space-y-3 flex flex-col">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <div className="flex items-center gap-2">
              <Flame className="w-4 h-4 text-rose-600" />
              <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wide">
                1. Systemic Failure Impact
              </h3>
            </div>
            <span className="px-1.5 py-0.5 rounded text-[9px] bg-rose-50 text-rose-700 border border-rose-200 font-mono font-bold">
              DEBTRANK
            </span>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Ranked by actual simulated capital loss and cascade defaults inflicted across the network if this institution fails first.
          </p>

          <div className="space-y-2 flex-1">
            {rankings.failure_impact_ranking.map((r) => (
              <div
                key={r.bank_id}
                onClick={() => onNavigateToBank(r.bank_id)}
                className="p-2.5 rounded bg-slate-50 border border-slate-200 hover:border-slate-400 transition-colors cursor-pointer group flex items-center justify-between text-xs"
              >
                <div className="flex items-center gap-2.5">
                  <span className="w-5 h-5 rounded bg-slate-200 text-slate-800 text-[11px] font-bold flex items-center justify-center font-mono">
                    {r.rank}
                  </span>
                  <div>
                    <span className="font-bold text-slate-900 group-hover:text-slate-700 transition-colors block">
                      {r.bank_name}
                    </span>
                    <span className="text-[10px] text-slate-500">{r.context_note}</span>
                  </div>
                </div>
                <span className="font-bold text-rose-700 num-mono text-xs">
                  {r.formatted_metric}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Dimension 2: PageRank Centrality */}
        <div className="inst-card p-4 space-y-3 flex flex-col">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <div className="flex items-center gap-2">
              <Share2 className="w-4 h-4 text-slate-700" />
              <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wide">
                2. Network Centrality
              </h3>
            </div>
            <span className="px-1.5 py-0.5 rounded text-[9px] bg-slate-100 text-slate-700 border border-slate-300 font-mono font-bold">
              PAGERANK
            </span>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Ranked by recursive interconnectedness and prominence as an interbank liquidity intermediary and counterparty hub.
          </p>

          <div className="space-y-2 flex-1">
            {rankings.centrality_ranking.map((r) => (
              <div
                key={r.bank_id}
                onClick={() => onNavigateToBank(r.bank_id)}
                className="p-2.5 rounded bg-slate-50 border border-slate-200 hover:border-slate-400 transition-colors cursor-pointer group flex items-center justify-between text-xs"
              >
                <div className="flex items-center gap-2.5">
                  <span className="w-5 h-5 rounded bg-slate-200 text-slate-800 text-[11px] font-bold flex items-center justify-center font-mono">
                    {r.rank}
                  </span>
                  <div>
                    <span className="font-bold text-slate-900 group-hover:text-slate-700 transition-colors block">
                      {r.bank_name}
                    </span>
                    <span className="text-[10px] text-slate-500">{r.context_note}</span>
                  </div>
                </div>
                <span className="font-bold text-slate-800 num-mono text-xs">
                  {r.formatted_metric}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Dimension 3: Exposure Concentration */}
        <div className="inst-card p-4 space-y-3 flex flex-col">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <div className="flex items-center gap-2">
              <PieChart className="w-4 h-4 text-amber-700" />
              <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wide">
                3. Exposure Concentration
              </h3>
            </div>
            <span className="px-1.5 py-0.5 rounded text-[9px] bg-amber-50 text-amber-700 border border-amber-200 font-mono font-bold">
              CLAIMS / CAP
            </span>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Ranked by interbank lending claims relative to capital equity buffer. High ratio indicates vulnerability to counterparty default.
          </p>

          <div className="space-y-2 flex-1">
            {rankings.concentration_ranking.map((r) => (
              <div
                key={r.bank_id}
                onClick={() => onNavigateToBank(r.bank_id)}
                className="p-2.5 rounded bg-slate-50 border border-slate-200 hover:border-slate-400 transition-colors cursor-pointer group flex items-center justify-between text-xs"
              >
                <div className="flex items-center gap-2.5">
                  <span className="w-5 h-5 rounded bg-slate-200 text-slate-800 text-[11px] font-bold flex items-center justify-center font-mono">
                    {r.rank}
                  </span>
                  <div>
                    <span className="font-bold text-slate-900 group-hover:text-slate-700 transition-colors block">
                      {r.bank_name}
                    </span>
                    <span className="text-[10px] text-slate-500">{r.context_note}</span>
                  </div>
                </div>
                <span className="font-bold text-amber-700 num-mono text-xs">
                  {r.formatted_metric}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
