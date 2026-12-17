import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts';
import { ScenarioComparisonItem } from '@/types/scenario';
import { formatINR } from '@/utils/formatters';

interface ScenarioComparisonChartProps {
  comparisons: ScenarioComparisonItem[];
}

export const ScenarioComparisonChart: React.FC<ScenarioComparisonChartProps> = ({
  comparisons,
}) => {
  const data = comparisons.map((c) => ({
    name: c.scenario_name,
    'Total Loss (₹ Cr)': parseFloat(c.total_capital_loss) || 0,
    'Credit Loss (₹ Cr)': parseFloat(c.credit_loss) || 0,
    'Fire-Sale Loss (₹ Cr)':
      (parseFloat(c.realized_loss) || 0) + (parseFloat(c.mtm_loss) || 0),
    'Default Count': c.default_count,
  }));

  return (
    <div className="w-full h-80">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 20, right: 30, left: 20, bottom: 20 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis
            dataKey="name"
            stroke="#64748B"
            style={{ fontSize: '11px', fontFamily: 'Inter' }}
          />
          <YAxis
            yAxisId="left"
            stroke="#64748B"
            tickFormatter={(val) => `₹${val}`}
            style={{ fontSize: '11px', fontFamily: 'JetBrains Mono' }}
          />
          <YAxis
            yAxisId="right"
            orientation="right"
            stroke="#D97706"
            allowDecimals={false}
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
            formatter={(value: any, name: any) => {
              if (name === 'Default Count') return [value, name];
              return [formatINR(Number(value)), name];
            }}
          />
          <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
          <Bar
            yAxisId="left"
            dataKey="Credit Loss (₹ Cr)"
            fill="#DC2626"
          />
          <Bar
            yAxisId="left"
            dataKey="Fire-Sale Loss (₹ Cr)"
            fill="#475569"
          />
          <Bar
            yAxisId="right"
            dataKey="Default Count"
            fill="#D97706"
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};
