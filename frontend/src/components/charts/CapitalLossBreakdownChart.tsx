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
import { formatINR } from '@/utils/formatters';

interface CapitalLossBreakdownChartProps {
  creditLoss: number;
  realizedLoss: number;
  mtmLoss: number;
}

export const CapitalLossBreakdownChart: React.FC<CapitalLossBreakdownChartProps> = ({
  creditLoss,
  realizedLoss,
  mtmLoss,
}) => {
  const data = [
    {
      name: 'Loss Decomposition',
      'Counterparty Credit': creditLoss,
      'Realized Haircuts': realizedLoss,
      'Mark-to-Market': mtmLoss,
    },
  ];

  return (
    <div className="w-full h-64">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 20, right: 30, left: 40, bottom: 20 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={true} horizontal={false} />
          <XAxis
            type="number"
            stroke="#64748B"
            tickFormatter={(val) => `₹${val} Cr`}
            style={{ fontSize: '11px', fontFamily: 'JetBrains Mono' }}
          />
          <YAxis
            type="category"
            dataKey="name"
            stroke="#64748B"
            style={{ fontSize: '11px', fontFamily: 'Inter' }}
            hide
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
            formatter={(value: any) => [formatINR(Number(value)), '']}
          />
          <Legend
            wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }}
          />
          <Bar dataKey="Counterparty Credit" stackId="a" fill="#DC2626" />
          <Bar dataKey="Realized Haircuts" stackId="a" fill="#D97706" />
          <Bar dataKey="Mark-to-Market" stackId="a" fill="#475569" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};
