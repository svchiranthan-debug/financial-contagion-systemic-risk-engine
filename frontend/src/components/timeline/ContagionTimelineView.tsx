import React, { useState } from 'react';
import { TimelineEvent } from '@/types/scenario';
import { formatINR, formatPercent } from '@/utils/formatters';
import { getEventTypeColor } from '@/utils/colors';
import { Filter, ArrowRight } from 'lucide-react';

interface ContagionTimelineViewProps {
  events: TimelineEvent[];
}

export const ContagionTimelineView: React.FC<ContagionTimelineViewProps> = ({ events }) => {
  const [selectedRound, setSelectedRound] = useState<number | 'ALL'>('ALL');
  const [selectedType, setSelectedType] = useState<string | 'ALL'>('ALL');

  const rounds = Array.from(new Set(events.map((e) => e.propagation_round))).sort((a, b) => a - b);
  const eventTypes = Array.from(new Set(events.map((e) => e.event_type)));

  const filteredEvents = events.filter((e) => {
    if (selectedRound !== 'ALL' && e.propagation_round !== selectedRound) return false;
    if (selectedType !== 'ALL' && e.event_type !== selectedType) return false;
    return true;
  });

  return (
    <div className="space-y-4">
      {/* Filter Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-white border border-slate-200 text-xs shadow-xs">
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-600" />
          <span className="font-semibold text-slate-800">Timeline Filters:</span>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Round Filter */}
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500">Round:</span>
            <select
              value={selectedRound}
              onChange={(e) =>
                setSelectedRound(e.target.value === 'ALL' ? 'ALL' : Number(e.target.value))
              }
              className="bg-white border border-slate-300 rounded px-2.5 py-1 text-slate-800 focus:outline-none focus:border-slate-500 font-mono text-xs"
            >
              <option value="ALL">All Rounds ({rounds.length})</option>
              {rounds.map((r) => (
                <option key={r} value={r}>
                  Round {r}
                </option>
              ))}
            </select>
          </div>

          {/* Event Type Filter */}
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500">Type:</span>
            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="bg-white border border-slate-300 rounded px-2.5 py-1 text-slate-800 focus:outline-none focus:border-slate-500 font-mono text-xs"
            >
              <option value="ALL">All Event Types ({eventTypes.length})</option>
              {eventTypes.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <span className="text-slate-500 font-mono text-xs">
            Showing {filteredEvents.length} of {events.length} events
          </span>
        </div>
      </div>

      {/* Events List */}
      <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
        {filteredEvents.map((ev) => {
          const color = getEventTypeColor(ev.event_type);
          const lossNum = parseFloat(ev.loss_amount) || 0;
          const saleNum = parseFloat(ev.sale_amount) || 0;
          const mtmNum = parseFloat(ev.mtm_loss) || 0;

          return (
            <div
              key={`${ev.sequence_number}-${ev.propagation_round}-${ev.affected_bank_id}`}
              className="p-3.5 rounded-lg border border-slate-200 bg-white hover:border-slate-300 transition-colors shadow-xs"
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-100 text-slate-700 border border-slate-200">
                    SEQ #{String(ev.sequence_number).padStart(2, '0')}
                  </span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-800 text-white">
                    ROUND {ev.propagation_round}
                  </span>
                  <span
                    className={`px-2 py-0.5 rounded text-[11px] font-bold border ${color.badgeBg} ${color.badgeText} ${color.border}`}
                  >
                    {ev.event_type}
                  </span>
                </div>

                <div className="flex items-center gap-2 text-xs">
                  <span className="text-slate-500 font-mono">Affected:</span>
                  <span className="font-bold text-slate-900">{ev.affected_bank_name}</span>
                </div>
              </div>

              {/* Event Description */}
              <p className="text-xs text-slate-700 mb-2 leading-relaxed">{ev.reason}</p>

              {/* Financial Quantities Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 p-2.5 rounded bg-slate-50 border border-slate-100 text-xs">
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase font-mono">
                    {ev.event_type === 'FORCED_ASSET_SALE' ? 'Sale Volume' : 'Loss Absorbed'}
                  </span>
                  <span className="font-bold text-rose-700 num-mono">
                    {ev.event_type === 'FORCED_ASSET_SALE'
                      ? formatINR(saleNum)
                      : ev.event_type === 'MARK_TO_MARKET_LOSS'
                      ? formatINR(mtmNum)
                      : formatINR(lossNum)}
                  </span>
                </div>

                <div>
                  <span className="text-slate-500 block text-[10px] uppercase font-mono">Capital Shift</span>
                  <span className="font-medium text-slate-800 num-mono flex items-center gap-1">
                    {formatINR(ev.capital_before, 0)} <ArrowRight className="w-3 h-3 text-slate-400" />{' '}
                    {formatINR(ev.capital_after, 0)}
                  </span>
                </div>

                <div>
                  <span className="text-slate-500 block text-[10px] uppercase font-mono">Post-Shock CAR</span>
                  <span
                    className={`font-bold num-mono ${
                      parseFloat(ev.capital_ratio_after) < 0.08 ? 'text-rose-700' : 'text-slate-900'
                    }`}
                  >
                    {formatPercent(ev.capital_ratio_after, 2)}
                  </span>
                </div>

                <div>
                  <span className="text-slate-500 block text-[10px] uppercase font-mono">Resulting State</span>
                  <span
                    className={`font-semibold text-[11px] ${
                      ev.resulting_status === 'DEFAULTED'
                        ? 'text-rose-700'
                        : ev.resulting_status === 'DISTRESSED'
                        ? 'text-amber-700'
                        : 'text-emerald-700'
                    }`}
                  >
                    {ev.resulting_status}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
