'use client';
import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell,  } from 'recharts';
import { MONTHLY_REVENUE_EXPENSES } from '@/constants/mockData';

const EXPENSE_BREAKDOWN = [
  { name: 'Maintenance', value: 9170, color: 'var(--accent)' },
  { name: 'Landscaping', value: 3200, color: 'var(--primary)' },
  { name: 'Security', value: 4800, color: '#16A34A' },
  { name: 'Admin', value: 2100, color: '#7C3AED' },
  { name: 'Utilities', value: 1800, color: '#2563EB' },
];

interface TooltipPayload { value: number; name: string; }

const BarTooltip = ({ active, payload, label }: { active?: boolean; payload?: TooltipPayload[]; label?: string }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-card border border-border rounded-xl shadow-elevated px-4 py-3">
      <p className="text-xs font-semibold text-muted-foreground mb-1.5">{label}</p>
      {payload.map((p, i) => (
        <div key={`btt-${i}`} className="flex justify-between gap-4 text-xs">
          <span className="text-muted-foreground">{p.name}</span>
          <span className="font-bold font-tabular">R{p.value.toLocaleString()}</span>
        </div>
      ))}
    </div>
  );
};

interface PiePayload { name: string; value: number; }
const PieTooltip = ({ active, payload }: { active?: boolean; payload?: { name: string; value: number; }[] }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-card border border-border rounded-xl shadow-elevated px-4 py-3">
      <p className="text-xs font-semibold text-foreground">{payload[0].name}</p>
      <p className="text-sm font-bold font-tabular text-foreground">R{payload[0].value.toLocaleString()}</p>
    </div>
  );
};

export default function FinancialCharts() {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 xl:grid-cols-3 2xl:grid-cols-3 gap-6">
      <div className="lg:col-span-2 card-base p-5">
        <h3 className="font-semibold text-base text-foreground mb-1">Monthly Revenue vs Expenses</h3>
        <p className="text-xs text-muted-foreground mb-4">Last 6 months — levy income vs operating costs</p>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={MONTHLY_REVENUE_EXPENSES} margin={{ top: 4, right: 4, bottom: 0, left: 0 }} barGap={3}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
            <XAxis dataKey="month" tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} width={32} />
            <Tooltip content={<BarTooltip />} />
            <Bar dataKey="revenue" name="Revenue" fill="var(--primary)" radius={[4, 4, 0, 0]} maxBarSize={22} />
            <Bar dataKey="expenses" name="Expenses" fill="var(--accent)" radius={[4, 4, 0, 0]} maxBarSize={22} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="card-base p-5">
        <h3 className="font-semibold text-base text-foreground mb-1">Expense Breakdown</h3>
        <p className="text-xs text-muted-foreground mb-4">MTD by category</p>
        <ResponsiveContainer width="100%" height={200}>
          <PieChart>
            <Pie data={EXPENSE_BREAKDOWN} cx="50%" cy="50%" innerRadius={52} outerRadius={80} paddingAngle={3} dataKey="value">
              {EXPENSE_BREAKDOWN.map((entry, i) => (
                <Cell key={`cell-exp-${i}`} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip content={<PieTooltip />} />
          </PieChart>
        </ResponsiveContainer>
        <div className="space-y-1.5 mt-2">
          {EXPENSE_BREAKDOWN.map((e, i) => (
            <div key={`exp-leg-${i}`} className="flex items-center justify-between text-xs">
              <div className="flex items-center gap-2">
                <div className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: e.color }} />
                <span className="text-muted-foreground">{e.name}</span>
              </div>
              <span className="font-semibold font-tabular text-foreground">R{e.value.toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}