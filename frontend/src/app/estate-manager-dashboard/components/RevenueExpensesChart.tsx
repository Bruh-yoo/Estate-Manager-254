'use client';
import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import type { MonthlyRevenueExpense } from '@/lib/api/finance';

interface TooltipPayload {
  value: number;
  name: string;
  color: string;
}

const CustomTooltip = ({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: TooltipPayload[];
  label?: string;
}) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-card border border-border rounded-xl shadow-elevated px-4 py-3">
      <p className="text-xs font-semibold text-muted-foreground mb-2">{label}</p>
      {payload.map((p, i) => (
        <div key={`bar-tip-${i}`} className="flex items-center justify-between gap-4">
          <span className="text-xs text-muted-foreground">{p.name}</span>
          <span className="text-sm font-bold font-tabular" style={{ color: p.color }}>
            KES {p.value.toLocaleString()}
          </span>
        </div>
      ))}
      {payload.length >= 2 && (
        <div className="flex items-center justify-between gap-4 border-t border-border mt-1.5 pt-1.5">
          <span className="text-xs font-semibold text-muted-foreground">Net</span>
          <span className="text-sm font-bold font-tabular text-success">
            KES {(payload[0].value - payload[1].value).toLocaleString()}
          </span>
        </div>
      )}
    </div>
  );
};

interface RevenueExpensesChartProps {
  data: MonthlyRevenueExpense[];
}

export default function RevenueExpensesChart({ data }: RevenueExpensesChartProps) {
  const chartData = data.length ? data : [{ month: '—', revenue: 0, expenses: 0 }];

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }} barGap={2}>
        <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
        <XAxis
          dataKey="month"
          tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }}
          axisLine={false}
          tickLine={false}
          tickFormatter={v => `${(v / 1000).toFixed(0)}k`}
          width={32}
        />
        <Tooltip content={<CustomTooltip />} />
        <Bar
          dataKey="revenue"
          name="Revenue"
          fill="var(--primary)"
          radius={[4, 4, 0, 0]}
          maxBarSize={20}
        />
        <Bar
          dataKey="expenses"
          name="Expenses"
          fill="var(--accent)"
          radius={[4, 4, 0, 0]}
          maxBarSize={20}
        />
      </BarChart>
    </ResponsiveContainer>
  );
}
