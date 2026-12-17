import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  ReferenceLine,
  Cell,
} from 'recharts';
import { NetworkNode } from '@/types/network';
import { formatPercent } from '@/utils/formatters';

interface SolvencyDistributionChartProps {
  nodes: NetworkNode[];
}

export const SolvencyDistributionChart: React.FC<SolvencyDistributionChartProps> = ({
  nodes,
}) => {
  const data = nodes.map((n) => ({
    name: n.bank_name,
    ratio: parseFloat(n.capital_ratio) || 0,
    status: n.status,
  }));

  const getBarColor = (ratio: number) => {
    if (ratio < 0.08) return '#DC2626'; // Red
    if (ratio < 0.1) return '#D97706'; // Amber
    return '#16A34A'; // Green
  };

  return (
    <div className="w-full h-64">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 20, right: 20, left: 10, bottom: 20 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis
            dataKey="name"
            stroke="#64748B"
            style={{ fontSize: '11px', fontFamily: 'Inter' }}
          />
          <YAxis
            stroke="#64748B"
            tickFormatter={(val) => `${(val * 100).toFixed(0)}%`}
            style={{ fontSize: '11px', fontFamily: 'JetBrains Mono' }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#FFFFFF',
              borderColor: '#E2E8F0',
              borderRadius: '0.375rem',
              boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
              fontSize: '12px',
              color: '#0F172A',
            }}
            formatter={(value: any) => [formatPercent(Number(value), 2), 'Capital Adequacy Ratio']}
          />
          <ReferenceLine
            y={0.08}
            stroke="#DC2626"
            strokeDasharray="4 4"
            label={{
              value: 'Solvency Threshold (8.0%)',
              fill: '#DC2626',
              fontSize: 11,
              position: 'insideTopRight',
            }}
          />
          <Bar dataKey="ratio">
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={getBarColor(entry.ratio)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};
