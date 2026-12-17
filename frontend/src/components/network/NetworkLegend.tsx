import React from 'react';
import { Info } from 'lucide-react';

export const NetworkLegend: React.FC = () => {
  return (
    <div className="p-3 rounded-lg bg-white/95 border border-slate-200 text-xs shadow-xs space-y-2">
      <div className="flex items-center gap-1.5 font-bold text-slate-800 text-[11px]">
        <Info className="w-3.5 h-3.5 text-slate-600" />
        <span>NETWORK TOPOLOGY LEGEND</span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1 border-t border-slate-100 text-[11px]">
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-emerald-50 border border-emerald-400" />
          <span className="text-slate-700">Active (CAR &ge; 8%)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-amber-50 border border-amber-400" />
          <span className="text-slate-700">Distressed (&lt; 8%)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-rose-50 border border-rose-400" />
          <span className="text-slate-700">Defaulted</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-4 h-0.5 bg-slate-700 rounded" />
          <span className="text-slate-700 font-medium">Lender &rarr; Borrower</span>
        </div>
      </div>
    </div>
  );
};
