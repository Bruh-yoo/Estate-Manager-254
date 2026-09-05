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
  PieChart as RePieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

const TABS = ['Financial', 'Members', 'Governance', 'Security', 'AI Reports'] as const;
type Tab = (typeof TABS)[number];

const MONTHLY_DATA = [
  { month: 'Jan', collected: 7800, billed: 9200, expenses: 3200 },
  { month: 'Feb', collected: 8100, billed: 9200, expenses: 2900 },
  { month: 'Mar', collected: 7600, billed: 9400, expenses: 4100 },
  { month: 'Apr', collected: 8400, billed: 9400, expenses: 3500 },
  { month: 'May', collected: 8900, billed: 9600, expenses: 3800 },
  { month: 'Jun', collected: 7950, billed: 9600, expenses: 3200 },
  { month: 'Jul', collected: 8214, billed: 9745, expenses: 3600 },
];

const PAYMENT_METHODS = [
  { name: 'M-Pesa', value: 68, color: '#45D15A' },
  { name: 'Bank Transfer', value: 24, color: '#2DB7FF' },
  { name: 'Cash', value: 8, color: '#F9B233' },
];

const ARREARS_AGING = [
  { range: '1 Month', count: 18, amount: 485000 },
  { range: '2 Months', count: 12, amount: 648000 },
  { range: '3+ Months', count: 8, amount: 398000 },
];

const MEMBER_GROWTH = [
  { month: 'Jan', active: 230, new: 4, churned: 1 },
  { month: 'Feb', active: 233, new: 5, churned: 2 },
  { month: 'Mar', active: 236, new: 4, churned: 1 },
  { month: 'Apr', active: 239, new: 6, churned: 3 },
  { month: 'May', active: 242, new: 5, churned: 2 },
  { month: 'Jun', active: 245, new: 4, churned: 1 },
  { month: 'Jul', active: 247, new: 3, churned: 1 },
];

const INCIDENT_DATA = [
  { month: 'Jan', incidents: 8, resolved: 7 },
  { month: 'Feb', incidents: 5, resolved: 5 },
  { month: 'Mar', incidents: 12, resolved: 10 },
  { month: 'Apr', incidents: 6, resolved: 6 },
  { month: 'May', incidents: 9, resolved: 8 },
  { month: 'Jun', incidents: 7, resolved: 7 },
  { month: 'Jul', incidents: 4, resolved: 2 },
];

const REPORT_TEMPLATES = [
  {
    id: 1,
    name: 'Monthly Financial Statement',
    category: 'Financial',
    lastRun: '2026-07-01',
    format: 'PDF',
  },
  {
    id: 2,
    name: 'Arrears Aging Report',
    category: 'Financial',
    lastRun: '2026-07-15',
    format: 'Excel',
  },
  {
    id: 3,
    name: 'Member Status Report',
    category: 'Members',
    lastRun: '2026-07-10',
    format: 'PDF',
  },
  {
    id: 4,
    name: 'Security Incident Summary',
    category: 'Security',
    lastRun: '2026-07-18',
    format: 'PDF',
  },
  {
    id: 5,
    name: 'Governance Compliance Report',
    category: 'Governance',
    lastRun: '2026-06-30',
    format: 'PDF',
  },
  {
    id: 6,
    name: 'AI Collections Forecast',
    category: 'AI',
    lastRun: '2026-07-19',
    format: 'Excel',
  },
];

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

  const monthlyData = (metrics?.monthlyRevenueExpenses ?? MONTHLY_DATA).map(row => ({
    month: row.month,
    collected: 'collected' in row ? row.collected : row.revenue,
    billed: 'billed' in row ? row.billed : row.revenue,
    expenses: row.expenses,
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
            <CardContent className="flex items-center gap-6">
              <ResponsiveContainer width="50%" height={180}>
                <RePieChart>
                  <Pie
                    data={PAYMENT_METHODS}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={75}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {PAYMENT_METHODS.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => [`${v}%`]} />
                </RePieChart>
              </ResponsiveContainer>
              <div className="space-y-3 flex-1">
                {PAYMENT_METHODS.map(m => (
                  <div key={m.name}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-white/60">{m.name}</span>
                      <span className="font-bold" style={{ color: m.color }}>
                        {m.value}%
                      </span>
                    </div>
                    <div className="h-1.5 rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${m.value}%`, backgroundColor: m.color }}
                      />
                    </div>
                  </div>
                ))}
              </div>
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
                <BarChart data={ARREARS_AGING} layout="vertical">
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
  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'Total Members', value: '247', color: '#45D15A' },
          { label: 'Active', value: '231', color: '#2DB7FF' },
          { label: 'New This Month', value: '3', color: '#6CFF74' },
          { label: 'Inactive', value: '16', color: '#F9B233' },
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
      <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold text-white">
              Member Growth Trend (2026)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={MEMBER_GROWTH}>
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
                  domain={[220, 260]}
                />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ color: 'rgba(255,255,255,0.5)', fontSize: '12px' }} />
                <Line
                  type="monotone"
                  dataKey="active"
                  stroke="#45D15A"
                  strokeWidth={2.5}
                  dot={{ fill: '#45D15A', r: 4 }}
                  name="Active Members"
                />
                <Line
                  type="monotone"
                  dataKey="new"
                  stroke="#2DB7FF"
                  strokeWidth={2}
                  dot={{ fill: '#2DB7FF', r: 3 }}
                  name="New Members"
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

function SecurityTab() {
  return (
    <motion.div
      className="space-y-6"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'Total Incidents (Jul)', value: '4', color: '#FF5252' },
          { label: 'Resolved', value: '2', color: '#45D15A' },
          { label: 'Visitors This Month', value: '312', color: '#2DB7FF' },
          { label: 'Camera Uptime', value: '94%', color: '#6CFF74' },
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
      <motion.div variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold text-white">
              Security Incidents (2026)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={INCIDENT_DATA}>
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
                />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ color: 'rgba(255,255,255,0.5)', fontSize: '12px' }} />
                <Bar
                  dataKey="incidents"
                  fill="#FF5252"
                  radius={[4, 4, 0, 0]}
                  name="Total Incidents"
                />
                <Bar dataKey="resolved" fill="#45D15A" radius={[4, 4, 0, 0]} name="Resolved" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

function ReportTemplatesTab() {
  const catColor: Record<string, string> = {
    Financial: '#45D15A',
    Members: '#2DB7FF',
    Security: '#FF5252',
    Governance: '#F9B233',
    AI: '#6CFF74',
  };
  return (
    <motion.div
      className="space-y-4"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.07 } } }}
    >
      <div className="flex items-center justify-between">
        <p className="text-sm text-white/50">{REPORT_TEMPLATES.length} report templates</p>
        <Button
          size="sm"
          className="gap-2"
          style={{ backgroundColor: '#45D15A', color: '#07140D' }}
        >
          <FileText size={14} /> New Report
        </Button>
      </div>
      {REPORT_TEMPLATES.map(r => (
        <motion.div
          key={r.id}
          variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
        >
          <Card className="border-0 shadow-sm card-hover" style={{ backgroundColor: '#10291D' }}>
            <CardContent className="p-4 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div
                  className="w-9 h-9 rounded-xl flex items-center justify-center"
                  style={{ backgroundColor: `${catColor[r.category] ?? '#C9CED6'}20` }}
                >
                  <FileText size={16} style={{ color: catColor[r.category] ?? '#C9CED6' }} />
                </div>
                <div>
                  <p className="font-semibold text-white text-sm">{r.name}</p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span
                      className="text-xs px-2 py-0.5 rounded-full"
                      style={{
                        backgroundColor: `${catColor[r.category] ?? '#C9CED6'}20`,
                        color: catColor[r.category] ?? '#C9CED6',
                      }}
                    >
                      {r.category}
                    </span>
                    <span className="text-xs text-white/30">Last run: {r.lastRun}</span>
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className="text-xs px-2 py-0.5 rounded-full"
                  style={{ backgroundColor: 'rgba(45,183,255,0.1)', color: '#2DB7FF' }}
                >
                  {r.format}
                </span>
                <Button
                  size="sm"
                  className="gap-1.5 h-8"
                  style={{ backgroundColor: '#45D15A', color: '#07140D' }}
                >
                  <Download size={12} /> Generate
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ))}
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
