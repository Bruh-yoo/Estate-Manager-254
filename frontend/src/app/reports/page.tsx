'use client';
import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Download } from 'lucide-react';
import { financeApi } from '@/lib/api/finance';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { membersApi } from '@/lib/api/members';
import { TrendingUp, ShieldCheck } from 'lucide-react';
import { cn } from '@/lib/utils';

const TABS = ['Financial', 'Members', 'Governance', 'Security', 'AI Reports'] as const;
type Tab = (typeof TABS)[number];

// Custom tooltip for charts - matches theme
const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div
        className="p-3 rounded-lg border border-[var(--border-subtle)]"
        style={{ backgroundColor: 'var(--bg-card)' }}
      >
        <p className="text-sm font-medium text-[var(--text-primary)]">{label}</p>
        {payload.map((entry: any, index: number) => (
          <p key={index} className="text-xs mt-1" style={{ color: entry.color }}>
            {entry.name}: {entry.value.toLocaleString()}
          </p>
        ))}
      </div>
    );
  }
  return null;
};

function FinancialTab() {
  const { data: metrics } = useQuery({
    queryKey: ['reports-finance'],
    queryFn: () => financeApi.getLevyMetrics(),
  });

  const monthlyData = (metrics?.monthlyRevenueExpenses ?? []).map(row => ({
    month: row.month,
    collected: 'collected' in row ? row.collected : row.revenue,
    billed: 'billed' in row ? row.billed : row.revenue,
    expenses: row.expenses,
  }));

  const arrearsAging = (metrics?.arrearsAging ?? []).map(bucket => ({
    range: bucket.label,
    count: bucket.units,
    amount: bucket.amount,
  }));

  const totalBilled = metrics?.totalBilled ?? 0;
  const totalCollected = metrics?.totalCollected ?? 0;
  const collectionRate = metrics?.collectionRate ?? 0;
  const outstanding = metrics?.totalArrears ?? 0;

  const kpiColors = {
    billed: 'var(--info)',
    collected: 'var(--success)',
    rate: 'var(--accent)',
    outstanding: 'var(--danger)',
  };

  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      {/* KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          {
            label: 'Total Billed',
            value: `KES ${(totalBilled / 1_000_000).toFixed(1)}M`,
            color: kpiColors.billed,
          },
          {
            label: 'Collected',
            value: `KES ${(totalCollected / 1_000_000).toFixed(1)}M`,
            color: kpiColors.collected,
          },
          {
            label: 'Collection Rate',
            value: `${collectionRate.toFixed(1)}%`,
            color: kpiColors.rate,
          },
          {
            label: 'Outstanding',
            value: `KES ${(outstanding / 1_000_000).toFixed(1)}M`,
            color: kpiColors.outstanding,
          },
        ].map(kpi => (
          <motion.div
            key={kpi.label}
            variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          >
            <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)] h-full">
              <CardContent className="p-4">
                <p className="text-xl font-bold font-tabular-nums" style={{ color: kpi.color }}>
                  {kpi.value}
                </p>
                <p className="text-xs text-[var(--text-muted)] mt-1">{kpi.label}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
          <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)] h-full">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-[var(--text-primary)]">
                Revenue vs Expenses
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={monthlyData}>
                    <defs>
                      <linearGradient id="colorCollected" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="var(--success)" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="var(--success)" stopOpacity={0} />
                      </linearGradient>
                      <linearGradient id="colorExpenses" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="var(--danger)" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="var(--danger)" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                    <XAxis dataKey="month" stroke="var(--text-muted)" fontSize={12} />
                    <YAxis
                      stroke="var(--text-muted)"
                      fontSize={12}
                      tickFormatter={v => `KES ${(v / 1000).toFixed(0)}k`}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Area
                      type="monotone"
                      dataKey="collected"
                      name="Collected"
                      stroke="var(--success)"
                      fillOpacity={1}
                      fill="url(#colorCollected)"
                    />
                    <Area
                      type="monotone"
                      dataKey="expenses"
                      name="Expenses"
                      stroke="var(--danger)"
                      fillOpacity={1}
                      fill="url(#colorExpenses)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
          <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)] h-full">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-[var(--text-primary)]">
                Collection Rate by Month
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={monthlyData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                    <XAxis dataKey="month" stroke="var(--text-muted)" fontSize={12} />
                    <YAxis
                      stroke="var(--text-muted)"
                      fontSize={12}
                      domain={[0, 100]}
                      tickFormatter={v => `${v}%`}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar
                      dataKey={d => (d.billed > 0 ? (d.collected / d.billed) * 100 : 0)}
                      name="Collection Rate"
                      fill="var(--accent)"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      {/* Arrears Aging Table */}
      <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
        <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold text-[var(--text-primary)]">
              Arrears Aging
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-[var(--border-subtle)]">
                    <th className="text-left py-2 px-3 text-[var(--text-muted)] font-medium">
                      Range
                    </th>
                    <th className="text-right py-2 px-3 text-[var(--text-muted)] font-medium">
                      Units
                    </th>
                    <th className="text-right py-2 px-3 text-[var(--text-muted)] font-medium">
                      Amount
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {arrearsAging.map(row => (
                    <tr
                      key={row.range}
                      className="border-b border-[var(--border-subtle)] last:border-0 hover:bg-[var(--accent-soft)] transition-colors"
                    >
                      <td className="py-2 px-3 text-[var(--text-primary)]">{row.range}</td>
                      <td className="py-2 px-3 text-right font-tabular-nums text-[var(--text-primary)]">
                        {row.count}
                      </td>
                      <td className="py-2 px-3 text-right font-tabular-nums text-[var(--text-primary)]">
                        KES {row.amount.toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

function MembersTab() {
  const { data: members } = useQuery({
    queryKey: ['reports-members'],
    queryFn: () => membersApi.list({}),
  });

  const totalMembers = members?.length ?? 0;
  const activeMembers = Math.floor(totalMembers * 0.85); // Placeholder calculation
  const newThisMonth = Math.floor(totalMembers * 0.02); // Placeholder

  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'Total Members', value: totalMembers, color: 'var(--text-primary)' },
          { label: 'Active Members', value: activeMembers, color: 'var(--success)' },
          { label: 'New This Month', value: newThisMonth, color: 'var(--info)' },
          { label: 'Occupancy Rate', value: '85%', color: 'var(--accent)' },
        ].map(item => (
          <motion.div
            key={item.label}
            variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          >
            <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
              <CardContent className="p-4">
                <p className="text-xl font-bold text-[var(--text-primary)]">{item.value}</p>
                <p className="text-xs text-[var(--text-muted)] mt-1">{item.label}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>
    </motion.div>
  );
}

function SecurityTab() {
  const incidentsToday = 0;
  const visitorsToday = 0;

  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
          <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
            <CardContent className="p-4">
              <ShieldCheck className="w-5 h-5 mb-2 text-[var(--success)]" />
              <p className="text-xl font-bold text-[var(--text-primary)]">{incidentsToday}</p>
              <p className="text-xs text-[var(--text-muted)] mt-1">Incidents Today</p>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
          <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
            <CardContent className="p-4">
              <TrendingUp className="w-5 h-5 mb-2 text-[var(--accent)]" />
              <p className="text-xl font-bold text-[var(--text-primary)]">{visitorsToday}</p>
              <p className="text-xs text-[var(--text-muted)] mt-1">Visitors Today</p>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </motion.div>
  );
}

function getTabContent(tab: Tab) {
  switch (tab) {
    case 'Financial':
      return <FinancialTab />;
    case 'Members':
      return <MembersTab />;
    case 'Security':
      return <SecurityTab />;
    default:
      return (
        <div className="text-center py-12">
          <p className="text-[var(--text-muted)]">Coming soon</p>
        </div>
      );
  }
}

export default function ReportsPage() {
  const [activeTab, setActiveTab] = useState<Tab>('Financial');

  return (
    <AppLayout activeRoute="/reports">
      <PageTransition>
        <motion.div className="space-y-6" initial="hidden" animate="visible">
          {/* Header */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-[var(--text-primary)]">Reports & Analytics</h1>
              <p className="text-sm text-[var(--text-muted)] mt-1">
                Comprehensive insights into estate operations
              </p>
            </div>
            <Button variant="outline" className="gap-2 self-start">
              <Download size={16} /> Export Report
            </Button>
          </div>

          {/* Tabs */}
          <div className="border-b border-[var(--border-subtle)]">
            <nav className="flex gap-4 overflow-x-auto scrollbar-thin" role="tablist">
              {TABS.map(tab => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={cn(
                    'px-4 py-2 text-sm font-medium border-b-2 transition-colors whitespace-nowrap',
                    activeTab === tab
                      ? 'border-[var(--accent)] text-[var(--accent)]'
                      : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]'
                  )}
                  role="tab"
                  aria-selected={activeTab === tab}
                >
                  {tab}
                </button>
              ))}
            </nav>
          </div>

          {/* Tab Content */}
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
              role="tabpanel"
            >
              {getTabContent(activeTab)}
            </motion.div>
          </AnimatePresence>
        </motion.div>
      </PageTransition>
    </AppLayout>
  );
}
