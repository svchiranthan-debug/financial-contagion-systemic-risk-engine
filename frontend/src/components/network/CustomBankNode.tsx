import { memo } from 'react';
import { Handle, Position, NodeProps } from '@xyflow/react';
import { NetworkNode } from '@/types/network';
import { formatINR, formatPercent } from '@/utils/formatters';
import { getStatusBadgeStyle } from '@/utils/colors';

export const CustomBankNode = memo(({ data, selected }: NodeProps) => {
  const nodeData = data as unknown as NetworkNode;
  const badge = getStatusBadgeStyle(nodeData.status);

  const getNodeStyle = () => {
    if (selected) return 'ring-2 ring-slate-900 border-slate-900 shadow-md bg-white';
    switch (nodeData.status) {
      case 'DEFAULTED':
        return 'border-rose-300 bg-rose-50/60 shadow-xs';
      case 'DISTRESSED':
        return 'border-amber-300 bg-amber-50/60 shadow-xs';
      default:
        return 'border-slate-200 bg-white shadow-xs hover:border-slate-400';
    }
  };

  return (
    <div
      className={`px-3.5 py-2.5 rounded-lg border min-w-[165px] transition-all cursor-pointer ${getNodeStyle()}`}
    >
      <Handle
        type="target"
        position={Position.Top}
        className="!w-2 !h-2 !bg-slate-700 !border-white"
      />
      <Handle
        type="source"
        position={Position.Bottom}
        className="!w-2 !h-2 !bg-slate-700 !border-white"
      />

      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="font-bold text-xs text-slate-900 truncate">{nodeData.bank_name}</span>
        <span
          className={`px-1.5 py-0.2 rounded text-[9px] font-bold border ${badge.bg} ${badge.text} ${badge.border}`}
        >
          {nodeData.status}
        </span>
      </div>

      <div className="space-y-1 text-[11px] text-slate-600 border-t border-slate-100 pt-1.5">
        <div className="flex justify-between">
          <span className="text-slate-500">Capital:</span>
          <span className="font-semibold text-slate-900 num-mono">{formatINR(nodeData.capital, 0)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-500">CAR:</span>
          <span
            className={`font-semibold num-mono ${
              parseFloat(nodeData.capital_ratio) < 0.08
                ? 'text-rose-600'
                : parseFloat(nodeData.capital_ratio) < 0.1
                ? 'text-amber-600'
                : 'text-emerald-600'
            }`}
          >
            {formatPercent(nodeData.capital_ratio, 1)}
          </span>
        </div>
        <div className="flex justify-between text-[10px] text-slate-500 pt-0.5">
          <span>PageRank:</span>
          <span className="num-mono font-medium text-slate-700">{nodeData.page_rank.toFixed(3)}</span>
        </div>
      </div>
    </div>
  );
});

CustomBankNode.displayName = 'CustomBankNode';
