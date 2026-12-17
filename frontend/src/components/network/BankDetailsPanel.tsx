import React from 'react';
import { NetworkNode, NetworkEdge } from '@/types/network';
import { StatusBadge } from '@/components/common/StatusBadge';
import { formatINR, formatPercent } from '@/utils/formatters';
import { X, Flame, ArrowUpRight, ArrowDownRight, Building2 } from 'lucide-react';

interface BankDetailsPanelProps {
  bank: NetworkNode;
  edges: NetworkEdge[];
  onClose: () => void;
  onSelectBank: (id: number) => void;
  onSimulateFailure: (id: number) => void;
}

export const BankDetailsPanel: React.FC<BankDetailsPanelProps> = ({
  bank,
  edges,
  onClose,
  onSelectBank,
  onSimulateFailure,
}) => {
  // Creditors: Lenders that lent money TO this bank (Source -> this bank as Target)
  // If this bank defaults, these lenders lose money!
  const exposedCreditors = edges.filter((e) => e.target_bank_id === bank.bank_id);

  // Debtors: Borrowers that this bank lent money TO (this bank as Source -> Target)
  // If these borrowers default, this bank loses money!
  const exposedBorrowers = edges.filter((e) => e.source_bank_id === bank.bank_id);

  const totalOutgoingLoans = exposedBorrowers.reduce(
    (sum, e) => sum + (parseFloat(e.exposure_amount) || 0),
    0
  );
  const totalIncomingDebt = exposedCreditors.reduce(
    (sum, e) => sum + (parseFloat(e.exposure_amount) || 0),
    0
  );

  return (
    <div className="w-full lg:w-96 bg-white border border-slate-200 rounded-lg shadow-md flex flex-col max-h-[600px] overflow-hidden text-xs">
      {/* Header */}
      <div className="flex items-center justify-between p-3.5 border-b border-slate-200 bg-slate-50">
        <div className="flex items-center gap-2">
          <Building2 className="w-4 h-4 text-slate-700" />
          <div>
            <h4 className="font-bold text-slate-900 text-sm">{bank.bank_name}</h4>
            <span className="text-[10px] text-slate-500 font-mono">ID: #{bank.bank_id}</span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={bank.status} />
          <button
            onClick={onClose}
            className="p-1 rounded text-slate-400 hover:text-slate-700 hover:bg-slate-200 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="p-3.5 overflow-y-auto space-y-4 flex-1">
        <div className="grid grid-cols-2 gap-2.5 p-2.5 rounded bg-slate-50 border border-slate-200 font-mono">
          <div>
            <span className="text-[10px] text-slate-500 uppercase block">Tier 1 Capital</span>
            <span className="font-bold text-slate-900 text-sm">{formatINR(bank.capital, 0)}</span>
          </div>
          <div>
            <span className="text-[10px] text-slate-500 uppercase block">Capital Ratio (CAR)</span>
            <span
              className={`font-bold text-sm ${
                parseFloat(bank.capital_ratio) < 0.08 ? 'text-rose-600' : 'text-slate-900'
              }`}
            >
              {formatPercent(bank.capital_ratio, 2)}
            </span>
          </div>
          <div>
            <span className="text-[10px] text-slate-500 uppercase block">In-Degree Claims</span>
            <span className="font-semibold text-slate-800">{formatINR(bank.weighted_in_degree, 0)}</span>
          </div>
          <div>
            <span className="text-[10px] text-slate-500 uppercase block">PageRank Centrality</span>
            <span className="font-semibold text-slate-800">{bank.page_rank.toFixed(4)}</span>
          </div>
        </div>

        {/* Action Button */}
        <button
          onClick={() => onSimulateFailure(bank.bank_id)}
          className="w-full flex items-center justify-center gap-1.5 py-2 rounded text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors"
        >
          <Flame className="w-3.5 h-3.5 text-rose-400" />
          <span>Simulate Default of {bank.bank_name}</span>
        </button>

        {/* Section: Who is exposed to this bank? (Creditors) */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between font-bold text-slate-900 pb-1 border-b border-slate-200">
            <span className="flex items-center gap-1">
              <ArrowDownRight className="w-3.5 h-3.5 text-rose-600" />
              Who is exposed to this bank? (Creditors)
            </span>
            <span className="font-mono text-[11px] text-slate-500 font-normal">
              {formatINR(totalIncomingDebt, 0)}
            </span>
          </div>
          <p className="text-[10px] text-slate-500">
            Creditor institutions that lent funds to {bank.bank_name} and will absorb losses if it defaults:
          </p>

          {exposedCreditors.length === 0 ? (
            <div className="p-2 rounded bg-slate-50 text-slate-400 text-center text-[11px]">
              No interbank creditor exposures to this institution.
            </div>
          ) : (
            <div className="space-y-1.5">
              {exposedCreditors.map((e, idx) => (
                <div
                  key={idx}
                  onClick={() => onSelectBank(e.source_bank_id)}
                  className="p-2 rounded bg-slate-50 border border-slate-200 hover:border-slate-400 transition-colors cursor-pointer flex items-center justify-between"
                >
                  <span className="font-semibold text-slate-900">{e.source_bank_name}</span>
                  <span className="font-mono font-bold text-rose-700">
                    {formatINR(e.exposure_amount, 0)} claim
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Section: Who does this bank expose? (Debtors) */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between font-bold text-slate-900 pb-1 border-b border-slate-200">
            <span className="flex items-center gap-1">
              <ArrowUpRight className="w-3.5 h-3.5 text-emerald-600" />
              Who does this bank expose? (Debtors)
            </span>
            <span className="font-mono text-[11px] text-slate-500 font-normal">
              {formatINR(totalOutgoingLoans, 0)}
            </span>
          </div>
          <p className="text-[10px] text-slate-500">
            Debtor institutions borrowing from {bank.bank_name} whose failure would inflict credit write-downs:
          </p>

          {exposedBorrowers.length === 0 ? (
            <div className="p-2 rounded bg-slate-50 text-slate-400 text-center text-[11px]">
              No outgoing interbank lending claims.
            </div>
          ) : (
            <div className="space-y-1.5">
              {exposedBorrowers.map((e, idx) => (
                <div
                  key={idx}
                  onClick={() => onSelectBank(e.target_bank_id)}
                  className="p-2 rounded bg-slate-50 border border-slate-200 hover:border-slate-400 transition-colors cursor-pointer flex items-center justify-between"
                >
                  <span className="font-semibold text-slate-900">{e.target_bank_name}</span>
                  <span className="font-mono font-bold text-slate-900">
                    {formatINR(e.exposure_amount, 0)} loaned
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
