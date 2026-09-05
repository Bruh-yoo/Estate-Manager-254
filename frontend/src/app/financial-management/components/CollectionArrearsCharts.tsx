'use client';
import React from 'react';
import {
  BarChart,
  Bar,
  ComposedChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import type { ArrearsBucket, LevyTrendPoint } from '@/lib/api/finance';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

interface CollectionArrearsChartsProps {
  levyTrend: LevyTrendPoint[];
  arrearsAging: ArrearsBucket[];
  collectionRate: number;
  totalArrears: number;
}

const fmtKes = (v: number) => `KES ${v.toLocaleString()}`;

export default function CollectionArrearsCharts({
  levyTrend,
  arrearsAging,
  collectionRate,
  totalArrears,
}: CollectionArrearsChartsProps) {
  const trendData = levyTrend.length
    ? levyTrend
    : [{ week: '—', billed: 0, collected: 0, rate: 0 }];

  const agingData = arrearsAging.map(b => ({
    name: b.label,
    amount: b.amount,
    units: b.units,
  }));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Levy Collection Trend</CardTitle>
          <p className="text-xs text-muted-foreground">
            Live billed vs collected — {collectionRate.toFixed(1)}% overall collection rate
          </p>
        </CardHeader>
        <CardContent className="pt-0">
          <ResponsiveContainer width="100%" height={220}>
            <ComposedChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
              <XAxis dataKey="week" tick={{ fontSize: 11 }} />
              <YAxis
                yAxisId="amount"
                tick={{ fontSize: 11 }}
                tickFormatter={v => `${(v / 1000).toFixed(0)}k`}
              />
              <YAxis
                yAxisId="rate"
                orientation="right"
                tick={{ fontSize: 11 }}
                tickFormatter={v => `${v}%`}
                domain={[0, 100]}
              />
              <Tooltip
                formatter={(value: number, name: string) =>
                  name === 'rate' ? `${value}%` : fmtKes(value)
                }
              />
              <Legend />
              <Bar
                yAxisId="amount"
                dataKey="billed"
                name="Billed"
                fill="var(--border)"
                radius={[3, 3, 0, 0]}
              />
              <Line
                yAxisId="amount"
                type="monotone"
                dataKey="collected"
                name="Collected"
                stroke="var(--primary)"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
              <Line
                yAxisId="rate"
                type="monotone"
                dataKey="rate"
                name="Collection %"
                stroke="var(--success)"
                strokeWidth={2}
                strokeDasharray="4 4"
                dot={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Arrears by Age</CardTitle>
          <p className="text-xs text-muted-foreground">Total outstanding: {fmtKes(totalArrears)}</p>
        </CardHeader>
        <CardContent className="pt-0">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={agingData} layout="vertical" margin={{ left: 8, right: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
              <XAxis
                type="number"
                tick={{ fontSize: 11 }}
                tickFormatter={v => `${(v / 1000).toFixed(0)}k`}
              />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={72} />
              <Tooltip formatter={(v: number) => fmtKes(v)} />
              <Bar dataKey="amount" name="Arrears" fill="var(--danger)" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}
