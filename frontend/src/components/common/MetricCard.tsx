import React from 'react';
import { LucideIcon } from 'lucide-react';

interface MetricCardProps {
  title: string;
  value: string;
  subtitle?: string;
  icon?: LucideIcon;
  trend?: {
    text: string;
    isPositive?: boolean;
  };
  severity?: 'normal' | 'low' | 'warning' | 'danger';
  className?: string;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  severity = 'normal',
  className = '',
}) => {
  const getSeverityStyle = () => {
    switch (severity) {
      case 'danger':
        return 'border-rose-300 bg-rose-50/40';
      case 'warning':
        return 'border-amber-300 bg-amber-50/40';
      case 'low':
        return 'border-emerald-300 bg-emerald-50/40';
      default:
        return 'border-slate-200 bg-white';
    }
  };

  const getIconStyle = () => {
    switch (severity) {
      case 'danger':
        return 'text-rose-600 bg-rose-100 border-rose-200';
      case 'warning':
        return 'text-amber-600 bg-amber-100 border-amber-200';
      case 'low':
        return 'text-emerald-600 bg-emerald-100 border-emerald-200';
      default:
        return 'text-slate-600 bg-slate-100 border-slate-200';
    }
  };

  return (
    <div
      className={`p-4 rounded-lg border shadow-xs transition-colors ${getSeverityStyle()} ${className}`}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">{title}</p>
          <h3 className="text-2xl font-bold text-slate-900 num-mono tracking-tight">{value}</h3>
        </div>
        {Icon && (
          <div className={`p-2 rounded border ${getIconStyle()}`}>
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>

      {(subtitle || trend) && (
        <div className="mt-3 flex items-center justify-between text-xs text-slate-500 border-t border-slate-100 pt-2.5">
          {subtitle && <span className="truncate pr-2">{subtitle}</span>}
          {trend && (
            <span
              className={`font-semibold num-mono shrink-0 ${
                trend.isPositive ? 'text-emerald-400' : 'text-rose-400'
              }`}
            >
              {trend.text}
            </span>
          )}
        </div>
      )}
    </div>
  );
};
