'use client';
import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';
import type { LevyTrendPoint } from '@/lib/api/finance';

interface TooltipPayload {
  value: number;
  name: string;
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
        <div key={`tip-${i}`} className="flex items-center justify-between gap-4">
          <span className="text-xs text-muted-foreground capitalize">
            {p.name === 'rate' ? 'Collection Rate' : p.name}
          </span>
          <span className="text-sm font-bold font-tabular text-foreground">
            {p.name === 'rate' ? `${p.value}%` : `KES ${p.value.toLocaleString()}`}
          </span>
        </div>
      ))}
    </div>
  );
};

interface LevyCollectionChartProps {
  data: LevyTrendPoint[];
}

export default function LevyCollectionChart({ data }: LevyCollectionChartProps) {
  const chartData = data.length ? data : [{ week: '—', billed: 0, collected: 0, rate: 0 }];
  const target = chartData.reduce((max, row) => Math.max(max, row.billed), 0) || 35000;

  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
        <defs>
          <linearGradient id="gradCollected" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="var(--primary)" stopOpacity={0.2} />
            <stop offset="95%" stopColor="var(--primary)" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="gradBilled" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="var(--muted-foreground)" stopOpacity={0.1} />
            <stop offset="95%" stopColor="var(--muted-foreground)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
        <XAxis
          dataKey="week"
          tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }}
          axisLine={false}
          tickLine={false}
          tickFormatter={v => `${(v / 1000).toFixed(0)}k`}
          width={40}
        />
        <Tooltip content={<CustomTooltip />} />
        <ReferenceLine
          y={target}
          stroke="var(--border)"
          strokeDasharray="4 4"
          label={{ value: 'Target', fontSize: 10, fill: 'var(--muted-foreground)' }}
        />
        <Area
          type="monotone"
          dataKey="billed"
          stroke="var(--border)"
          strokeWidth={1.5}
          fill="url(#gradBilled)"
          name="Billed"
        />
        <Area
          type="monotone"
          dataKey="collected"
          stroke="var(--primary)"
          strokeWidth={2}
          fill="url(#gradCollected)"
          name="Collected"
          dot={{ r: 3, fill: 'var(--primary)' }}
          activeDot={{ r: 5 }}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
