'use client';
import React from 'react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts';
import { LEVY_COLLECTION_TREND } from '@/constants/mockData';

interface TooltipPayload {
  value: number;
  name: string;
}

const CustomTooltip = ({ active, payload, label }: { active?: boolean; payload?: TooltipPayload[]; label?: string }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-card border border-border rounded-xl shadow-elevated px-4 py-3">
      <p className="text-xs font-semibold text-muted-foreground mb-2">{label}</p>
      {payload.map((p, i) => (
        <div key={`tip-${i}`} className="flex items-center justify-between gap-4">
          <span className="text-xs text-muted-foreground capitalize">{p.name === 'rate' ? 'Collection Rate' : p.name}</span>
          <span className="text-sm font-bold font-tabular text-foreground">
            {p.name === 'rate' ? `${p.value}%` : `R${p.value.toLocaleString()}`}
          </span>
        </div>
      ))}
    </div>
  );
};

export default function LevyCollectionChart() {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={LEVY_COLLECTION_TREND} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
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
        <XAxis dataKey="week" tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} tickFormatter={(v) => `R${(v / 1000).toFixed(0)}k`} width={40} />
        <Tooltip content={<CustomTooltip />} />
        <ReferenceLine y={35000} stroke="var(--border)" strokeDasharray="4 4" label={{ value: 'Target', fontSize: 10, fill: 'var(--muted-foreground)' }} />
        <Area type="monotone" dataKey="billed" stroke="var(--border)" strokeWidth={1.5} fill="url(#gradBilled)" name="Billed" />
        <Area type="monotone" dataKey="collected" stroke="var(--primary)" strokeWidth={2} fill="url(#gradCollected)" name="Collected" dot={{ r: 3, fill: 'var(--primary)' }} activeDot={{ r: 5 }} />
      </AreaChart>
    </ResponsiveContainer>
  );
}