'use client';
import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { BarChart3, Download, FileText, Calendar } from 'lucide-react';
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
import EmptyState from '@/components/ui/EmptyState';
import { membersApi } from '@/lib/api/members';
import { securityApi } from '@/lib/api/security';
import { TrendingUp, ShieldCheck } from 'lucide-react';

const TABS = ['Financial', 'Members', 'Governance', 'Security', 'AI Reports'] as const;
type Tab = (typeof TABS)[number];

const tooltipStyle = {
  backgroundColor: '#10291D',
  border: '1px solid rgba(255,255,255,0.1)',
  borderRadius: '8px',
  color: '#fff',
};

function FinancialTab() {
  const { data: metrics } = useQuery({
    queryKey: ['reports-finance'],
    queryFn: () => financeApi.getLevyMetrics(),
  });

  // Live data only — no fabricated fallback series.
  const monthlyData = (metrics?.monthlyRevenueExpenses ?? []).map(row => ({
    month: row.month,
    collected: 'collected' in row ? row.collected : row.revenue,
    billed: 'billed' in row ? row.billed : row.revenue,
    expenses: row.expenses,
  }));

  // Backend provides real arrears aging buckets via /finance metrics.
  const arrearsAging = (metrics?.arrearsAging ?? []).map(bucket => ({
    range: bucket.label,
    count: bucket.units,
    amount: bucket.amount,
  }));

  const totalBilled = metrics?.totalBilled ?? 0;
  const totalCollected = metrics?.totalCollected ?? 0;
  const collectionRate = metrics?.collectionRate ?? 0;
  const outstanding = metrics?.totalArrears ?? 0;

  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          {
            label: 'Total Billed',
            value: `KES ${(totalBilled / 1_000_000).toFixed(1)}M`,
            color: '#2DB7FF',
          },
          {
            label: 'Collected',
            value: `KES ${(totalCollected / 1_000_000).toFixed(1)}M`,
            color: '#45D15A',
          },
          { label: 'Collection Rate', value: `${collectionRate.toFixed(1)}%`, color: '#6CFF74' },
          {
            label: 'Outstanding',
            value: `KES ${(outstanding / 1_000_000).toFixed(1)}M`,
            color: '#FF5252',
          },
        ].map(kpi => (
          <motion.div
            key={kpi.label}
            variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          >
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-4">
                <p className="text-xl font-bold" style={{ color: kpi.color }}>
                  {kpi.value}
                </p>
                <p className="text-xs text-white/40 mt-1">{kpi.label}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
          <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-white">
                Collections vs Billed (2026)
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={monthlyData}>
                  <defs>
                    <linearGradient id="colGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#45D15A" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#45D15A" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="billGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2DB7FF" stopOpacity={0.2} />
                      <stop offset="95%" stopColor="#2DB7FF" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis
                    dataKey="month"
                    tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={v => `${(v / 1000).toFixed(0)}K`}
                  />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    formatter={(v: number) => [`KES ${(v / 1000).toFixed(0)}K`]}
                  />
                  <Area
                    type="monotone"
                    dataKey="billed"
                    stroke="#2DB7FF"
                    fill="url(#billGrad)"
                    strokeWidth={2}
                    name="Billed"
                  />
                  <Area
                    type="monotone"
                    dataKey="collected"
                    stroke="#45D15A"
                    fill="url(#colGrad)"
                    strokeWidth={2}
                    name="Collected"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
          <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-white">
                Payment Methods Breakdown
              </CardTitle>
            </CardHeader>
            <CardContent>
              {/* Backend gap: /finance/transactions does not carry the payment
                  method (method lives on the payment record), and no aggregate
                  endpoint exists, so no real breakdown can be shown. */}
              <EmptyState
                icon={BarChart3}
                title="No payment-method breakdown API yet"
                description="Payment methods are stored on individual payment records, but the backend does not expose a per-method aggregate endpoint, so this breakdown cannot be computed reliably yet."
              />
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          className="lg:col-span-2"
        >
          <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-white">
                Arrears Aging Analysis
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={arrearsAging} layout="vertical">
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="rgba(255,255,255,0.05)"
                    horizontal={false}
                  />
                  <XAxis
                    type="number"
                    tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={v => `KES ${(v / 1000).toFixed(0)}K`}
                  />
                  <YAxis
                    type="category"
                    dataKey="range"
                    tick={{ fill: 'rgba(255,255,255,0.6)', fontSize: 12 }}
                    axisLine={false}
                    tickLine={false}
                    width={70}
                  />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    formatter={(v: number) => [`KES ${v.toLocaleString()}`]}
                  />
                  <Bar dataKey="amount" fill="#FF5252" radius={[0, 6, 6, 0]} name="Amount (KES)" />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </motion.div>
  );
}

function MembersTab() {
  // Backend gap: membersApi.list provides the current roster (from which
  // total/active/inactive are derived), but there is no member-growth or
  // join-history endpoint, so the growth trend chart cannot be drawn.
  const { data: members, isLoading } = useQuery({
    queryKey: ['reports-members'],
    queryFn: () => membersApi.list({ skip: 0, limit: 500 }),
  });

  const list = members ?? [];
  const activeCount = list.filter(m => m.status.toLowerCase() === 'active').length;
  const inactiveCount = list.filter(m => m.status.toLowerCase() !== 'active').length;

  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'Total Members', value: String(list.length), color: '#45D15A' },
          { label: 'Active', value: String(activeCount), color: '#2DB7FF' },
          { label: 'Inactive', value: String(inactiveCount), color: '#F9B233' },
          { label: 'New This Month', value: '—', color: '#6CFF74' },
        ].map(kpi => (
          <motion.div
            key={kpi.label}
            variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          >
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-4">
                <p className="text-xl font-bold" style={{ color: kpi.color }}>
                  {isLoading ? '…' : kpi.value}
                </p>
                <p className="text-xs text-white/40 mt-1">{kpi.label}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>
      <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold text-white">
              Member Growth Trend (2026)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <EmptyState
              icon={TrendingUp}
              title="No member-growth history API yet"
              description="The backend stores the current member roster but no join/churn history endpoint, so a growth-over-time trend cannot be computed yet."
            />
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

function SecurityTab() {
  // KPIs derive from live security data. Backend gap: there is no
  // month-by-month incident history or camera-uptime endpoint, so the
  // previous fabricated trend chart was removed.
  const incidentsQuery = useQuery({
    queryKey: ['reports-incidents'],
    queryFn: () => securityApi.listIncidents(0, 500),
  });
  const visitorsQuery = useQuery({
    queryKey: ['reports-visitors'],
    queryFn: () => securityApi.listVisitors(0, 500),
  });

  const incidents = incidentsQuery.data ?? [];
  const visitors = visitorsQuery.data ?? [];
  const resolvedCount = incidents.filter(i => i.status.toLowerCase() === 'resolved').length;
  const now = new Date();
  const visitorsThisMonth = visitors.filter(v => {
    const d = new Date(v.check_in);
    return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
  }).length;
  const isLoading = incidentsQuery.isLoading || visitorsQuery.isLoading;

  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'Total Incidents', value: String(incidents.length), color: '#FF5252' },
          { label: 'Resolved', value: String(resolvedCount), color: '#45D15A' },
          { label: 'Visitors This Month', value: String(visitorsThisMonth), color: '#2DB7FF' },
          { label: 'Camera Uptime', value: '—', color: '#6CFF74' },
        ].map(kpi => (
          <motion.div
            key={kpi.label}
            variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          >
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-4">
                <p className="text-xl font-bold" style={{ color: kpi.color }}>
                  {isLoading ? '…' : kpi.value}
                </p>
                <p className="text-xs text-white/40 mt-1">{kpi.label}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>
      <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold text-white">
              Security Incidents (2026)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <EmptyState
              icon={ShieldCheck}
              title="No incident-history API yet"
              description="Incidents can be listed individually, but the backend has no month-aggregated incident-history or camera-uptime endpoint, so these trend charts cannot be drawn yet."
            />
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

function ReportTemplatesTab() {
  // Backend gap: no report-templates or report-generation endpoint exists.
  return (
    <motion.div
      className="space-y-4"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.07 } } }}
    >
      <EmptyState
        icon={FileText}
        title="No reports API yet"
        description="The backend does not expose report templates or a report-generation endpoint, so saved templates and run history cannot be shown yet."
      />
    </motion.div>
  );
}
export default function ReportsPage() {
  const [activeTab, setActiveTab] = useState<Tab>('Financial');

  return (
    <AppLayout activeRoute="/reports">
      <PageTransition>
        <div className="space-y-6">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #F9B233, #CC8800)' }}
              >
                <BarChart3 size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">Reports & Analytics</h1>
                <p className="text-sm text-white/50">
                  Financial · Members · Governance · Security · AI
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                className="gap-2 border-white/20 text-white/70 hover:text-white"
              >
                <Calendar size={14} /> Date Range
              </Button>
              <Button
                size="sm"
                variant="outline"
                className="gap-2 border-white/20 text-white/70 hover:text-white"
              >
                <Download size={14} /> Export All
              </Button>
            </div>
          </div>

          <div
            className="flex gap-1 p-1 rounded-xl overflow-x-auto"
            style={{ backgroundColor: '#10291D' }}
          >
            {TABS.map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className="flex-shrink-0 py-2 px-3 rounded-lg text-sm font-medium transition-all duration-200"
                style={
                  activeTab === tab
                    ? { backgroundColor: '#45D15A', color: '#07140D' }
                    : { color: 'rgba(255,255,255,0.5)' }
                }
              >
                {tab}
              </button>
            ))}
          </div>

          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              {activeTab === 'Financial' && <FinancialTab />}
              {activeTab === 'Members' && <MembersTab />}
              {activeTab === 'Governance' && (
                <div className="text-center py-16 text-white/40">
                  <BarChart3 size={40} className="mx-auto mb-3 opacity-30" />
                  <p className="text-sm">Governance reports coming soon</p>
                </div>
              )}
              {activeTab === 'Security' && <SecurityTab />}
              {activeTab === 'AI Reports' && <ReportTemplatesTab />}
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
