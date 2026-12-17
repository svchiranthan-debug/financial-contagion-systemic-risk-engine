import React, { useEffect, useState } from 'react';
import { fetchBankProfile, fetchBanks } from '@/api/banks';
import { Bank, BankSystemicProfile } from '@/types/bank';
import { MetricCard } from '@/components/common/MetricCard';
import { StatusBadge } from '@/components/common/StatusBadge';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { formatINR, formatPercent } from '@/utils/formatters';
import {
  Building2,
  DollarSign,
  Share2,
  Percent,
  Flame,
  ArrowLeft,
  PieChart,
} from 'lucide-react';

interface BankDrillDownPageProps {
  bankId: number;
  onBack: () => void;
  onSelectBank: (id: number) => void;
  onSimulateBankFailure: (bankId: number) => void;
}

export const BankDrillDownPage: React.FC<BankDrillDownPageProps> = ({
  bankId,
  onBack,
  onSelectBank,
  onSimulateBankFailure,
}) => {
  const [banksList, setBanksList] = useState<Bank[]>([]);
  const [profile, setProfile] = useState<BankSystemicProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadProfile = async (targetId: number) => {
    setLoading(true);
    setError(null);
    try {
      const [allBanks, prof] = await Promise.all([
        fetchBanks(),
        fetchBankProfile(targetId, '0.0000'),
      ]);
      setBanksList(allBanks);
      setProfile(prof);
    } catch (err: any) {
      setError(err.message || 'Failed to load bank systemic profile.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile(bankId);
  }, [bankId]);

  if (loading) return <LoadingSpinner message="Calculating institution systemic centrality and failure fallout..." />;
  if (error) return <ErrorAlert message={error} onRetry={() => loadProfile(bankId)} />;
  if (!profile) return null;

  const currentBankData = banksList.find((b) => b.id === bankId);
  const capRatio = parseFloat(profile.capital_ratio) || 0;
  const isDistressed = capRatio < 0.08;

  return (
    <div className="space-y-6">
      {/* Header & Bank Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="p-1.5 rounded text-slate-500 hover:text-slate-900 hover:bg-slate-100 transition-colors border border-slate-300 shadow-xs"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <div className="flex items-center gap-2.5">
              <h2 className="text-xl font-bold text-slate-900">{profile.bank_name}</h2>
              <StatusBadge status={isDistressed ? 'DISTRESSED' : 'ACTIVE'} />
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Institution ID: {profile.bank_id} • Balance Sheet & Macroprudential Systemic Profile
            </p>
          </div>
        </div>

        {/* Bank Switcher Dropdown */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500 font-medium">Switch Bank:</span>
          <select
            value={bankId}
            onChange={(e) => onSelectBank(Number(e.target.value))}
            className="bg-white border border-slate-300 rounded px-2.5 py-1.5 text-xs text-slate-900 focus:outline-none focus:border-slate-500 font-semibold shadow-xs"
          >
            {banksList.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name} (ID: {b.id})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Primary Balance Sheet Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        <MetricCard
          title="Tier 1 Capital"
          value={formatINR(profile.capital, 0)}
          subtitle="Loss-Absorbing Equity"
          icon={DollarSign}
          severity="normal"
        />
        <MetricCard
          title="Capital Adequacy (CAR)"
          value={formatPercent(profile.capital_ratio, 2)}
          subtitle="Regulatory Minimum: 8.00%"
          icon={Percent}
          severity={isDistressed ? 'danger' : 'low'}
          trend={{
            text: isDistressed ? 'SOLVENCY DEFICIT' : 'ADEQUATE BUFFER',
            isPositive: !isDistressed,
          }}
        />
        <MetricCard
          title="Total Assets"
          value={formatINR(profile.total_assets, 0)}
          subtitle={`External Debt: ${formatINR(profile.total_liabilities, 0)}`}
          icon={Building2}
          severity="normal"
        />
        <MetricCard
          title="Cash & Liquid Reserves"
          value={formatINR(currentBankData?.cash || '0', 0)}
          subtitle={`RWA: ${formatINR(currentBankData?.risk_weighted_assets || '0', 0)}`}
          icon={Share2}
          severity="normal"
        />
      </div>

      {/* Systemic Metrics & Failure Fallout Bar */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Systemic Failure Impact Simulation Card */}
        <div className="inst-card p-4 space-y-3 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-2 border-b border-slate-200">
              <span className="text-xs font-bold uppercase tracking-wide text-slate-900 flex items-center gap-1.5">
                <Flame className="w-4 h-4 text-rose-600" />
                Simulated Failure Fallout
              </span>
              <span className="px-1.5 py-0.5 rounded text-[9px] font-mono bg-rose-50 text-rose-700 border border-rose-200 font-bold">
                DEBTRANK
              </span>
            </div>
            <p className="text-xs text-slate-600 mt-2 leading-relaxed">
              If <span className="font-semibold text-slate-900">{profile.bank_name}</span> defaults unexpectedly, it triggers <span className="font-bold text-rose-700">{formatINR(profile.failure_impact.total_capital_loss_caused, 2)}</span> of systemic loss ({profile.failure_impact.additional_defaults} cascade defaults caused).
            </p>
          </div>

          <div className="space-y-2 pt-2 border-t border-slate-200">
            <div className="flex justify-between text-xs">
              <span className="text-slate-500">Systemic DebtRank:</span>
              <span className="font-bold text-rose-700 num-mono">
                {formatPercent(profile.failure_impact.debtrank_score, 2)}
              </span>
            </div>
            <button
              onClick={() => onSimulateBankFailure(profile.bank_id)}
              className="w-full flex items-center justify-center gap-1.5 py-2 rounded text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors"
            >
              <Flame className="w-3.5 h-3.5" />
              <span>Simulate Full Cascade in Stress Engine</span>
            </button>
          </div>
        </div>

        {/* Centrality Profile Card */}
        <div className="inst-card p-4 space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-900">
              Network Centrality Profile
            </span>
            <span className="text-[10px] font-mono text-slate-500">TOPOLOGY</span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">PageRank Centrality:</span>
              <span className="font-bold text-slate-900 num-mono">{profile.centrality.pagerank.toFixed(4)}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">Betweenness Centrality:</span>
              <span className="font-bold text-slate-900 num-mono">{profile.centrality.betweenness_centrality.toFixed(4)}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">In-Degree Claims:</span>
              <span className="font-bold text-slate-900 num-mono">{profile.centrality.in_degree} Counterparties</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-600 font-medium">Out-Degree Borrowers:</span>
              <span className="font-bold text-slate-900 num-mono">{profile.centrality.out_degree} Borrowers</span>
            </div>
          </div>
        </div>

        {/* Exposure Concentration Card */}
        <div className="inst-card p-4 space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-900">
              Exposure Concentration
            </span>
            <span className="text-[10px] font-mono text-slate-500">LEVERAGE</span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">Outgoing Interbank Lending:</span>
              <span className="font-bold text-slate-900 num-mono">{formatINR(profile.concentration.total_outgoing_exposure, 0)}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">Incoming Interbank Debt:</span>
              <span className="font-bold text-slate-900 num-mono">{formatINR(profile.concentration.total_incoming_exposure, 0)}</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-600 font-medium">Outgoing / Capital Leverage:</span>
              <span className="font-bold text-amber-700 num-mono">
                {formatPercent(profile.concentration.outgoing_exposure_to_capital, 1)}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Bilateral Exposure Breakdown Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Outgoing Exposure Card */}
        <div className="inst-card p-4 space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-800 flex items-center gap-2">
              <PieChart className="w-4 h-4 text-slate-600" />
              Largest Bilateral Exposure Counterparty
            </span>
            <span className="text-[10px] font-mono text-slate-500">CONCENTRATION</span>
          </div>

          <div className="space-y-2.5 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">Largest Counterparty Name:</span>
              <span className="font-bold text-slate-900">
                {profile.concentration.largest_counterparty_name || 'None'}
              </span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">Largest Exposure Volume:</span>
              <span className="font-bold text-slate-900 num-mono">
                {formatINR(profile.concentration.largest_counterparty_exposure, 0)}
              </span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-600 font-medium">Largest Exposure / Capital:</span>
              <span className="font-bold text-amber-700 num-mono">
                {formatPercent(profile.concentration.largest_exposure_to_capital, 1)}
              </span>
            </div>
          </div>
        </div>

        {/* Counterparty Risk Profile Card */}
        <div className="inst-card p-4 space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-200">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-800">
              Solvency Buffer & Risk-Weighted Assessment
            </span>
            <span className="text-[10px] font-mono text-slate-500">CAPITAL BASE</span>
          </div>

          <div className="space-y-2.5 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">Net Assets Buffer:</span>
              <span className="font-bold text-slate-900 num-mono">
                {formatINR(parseFloat(profile.total_assets) - parseFloat(profile.total_liabilities), 0)}
              </span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-600 font-medium">Incoming Debt / Capital:</span>
              <span className="font-bold text-slate-900 num-mono">
                {formatPercent(profile.concentration.incoming_exposure_to_capital, 1)}
              </span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-600 font-medium">Macro Solvency State:</span>
              <span className="font-bold num-mono text-emerald-700">
                {isDistressed ? 'DISTRESSED CAPITAL DEFICIT' : 'REGULATORY COMPLIANT'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
