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
import { UnifiedBankSummary } from '@/types/scenario';
import { formatINR } from '@/utils/formatters';

interface SystemCapitalImpactChartProps {
  bankSummaries: UnifiedBankSummary[];
}

export const SystemCapitalImpactChart: React.FC<SystemCapitalImpactChartProps> = ({
  bankSummaries,
}) => {
  const data = bankSummaries.map((b) => {
    const initCap = parseFloat(b.initial_capital) || 0;
    const finalCap = parseFloat(b.final_capital) || 0;
    const loss = Math.max(0, initCap - finalCap);

    return {
      name: b.bank_name,
      'Remaining Capital': finalCap,
      'Capital Loss': loss,
      status: b.final_status,
    };
  });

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
            tickFormatter={(val) => `₹${val}`}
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
            formatter={(value: any, name: any) => [formatINR(Number(value)), name]}
          />
          <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
          <Bar dataKey="Remaining Capital" stackId="a" fill="#1E293B" />
          <Bar dataKey="Capital Loss" stackId="a" fill="#DC2626" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};
