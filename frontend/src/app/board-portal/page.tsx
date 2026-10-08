/**
 * SilverBirch Estate Manager — Board Portal
 * Updated: shadcn/ui components + Framer Motion animations
 */
'use client';
import React, { useEffect, useState } from 'react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import AppLayout from '@/components/AppLayout';
import {
  Gavel,
  Calendar,
  CheckCircle,
  XCircle,
  Users,
  FileText,
  TrendingUp,
  type LucideIcon,
} from 'lucide-react';
import { governanceApi, type BoardMeeting, type Resolution } from '@/lib/api/governance';
import { financeApi, type LevyMetrics } from '@/lib/api/finance';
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
  Legend,
} from 'recharts';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import PageTransition from '@/components/ui/PageTransition';

const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.08 } },
};
const cardVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

function MeetingStatusBadge({ status }: { status: BoardMeeting['status'] }) {
  const variantMap: Record<
    BoardMeeting['status'],
    'default' | 'secondary' | 'destructive' | 'outline'
  > = {
    scheduled: 'secondary',
    in_progress: 'default',
    completed: 'outline',
    cancelled: 'destructive',
  };
  const labelMap: Record<BoardMeeting['status'], string> = {
    scheduled: 'Scheduled',
    in_progress: 'In Progress',
    completed: 'Completed',
    cancelled: 'Cancelled',
  };
  return <Badge variant={variantMap[status]}>{labelMap[status]}</Badge>;
}

function ResolutionStatusBadge({ status }: { status: Resolution['status'] }) {
  const variantMap: Record<
    Resolution['status'],
    'default' | 'secondary' | 'destructive' | 'outline'
  > = {
    draft: 'secondary',
    voting: 'default',
    approved: 'outline',
    rejected: 'destructive',
    proposed: 'default',
  };
  const labelMap: Record<Resolution['status'], string> = {
    draft: 'Draft',
    proposed: 'Proposed',
    voting: 'Voting',
    approved: 'Approved',
    rejected: 'Rejected',
  };
  return <Badge variant={variantMap[status]}>{labelMap[status]}</Badge>;
}

export default function BoardPortalPage() {
  const [meetings, setMeetings] = useState<BoardMeeting[]>([]);
  const [resolutions, setResolutions] = useState<Resolution[]>([]);
  const [metrics, setMetrics] = useState<LevyMetrics | null>(null);
  const [financeCharts, setFinanceCharts] = useState<{
    monthly: { month: string; revenue: number; expenses: number }[];
    levy: { week: string; billed: number; collected: number; rate: number }[];
  }>({ monthly: [], levy: [] });
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      governanceApi.listMeetings(),
      governanceApi.listResolutions(),
      financeApi.getLevyMetrics(),
    ])
      .then(([m, r, levyMetrics]) => {
        setMeetings(m);
        setResolutions(r);
        setMetrics(levyMetrics);
        setFinanceCharts({
          monthly: levyMetrics.monthlyRevenueExpenses,
          levy: levyMetrics.levyTrend,
        });
        setLoadError(null);
        setLoading(false);
      })
      .catch(() => {
        setMeetings([]);
        setResolutions([]);
        setMetrics(null);
        setFinanceCharts({ monthly: [], levy: [] });
        setLoadError('Unable to load board portal data from the backend.');
        setLoading(false);
      });
  }, []);

  // KPI values derive from the live backend data loaded above — not the old
  // hardcoded figures. Backend gap: no dedicated summary endpoint exists, so
  // open-resolution and next-meeting figures aggregate from the loaded lists.
  const openResolutions = resolutions.filter(r => r.status === 'voting' || r.status === 'proposed');
  const upcomingMeetings = [...meetings]
    .filter(m => m.status === 'scheduled')
    .sort((a, b) => a.date.localeCompare(b.date));
  const nextMeeting = upcomingMeetings[0] ?? null;
  const money = new Intl.NumberFormat('en-KE', { notation: 'compact', maximumFractionDigits: 1 });

  const kpiCards = [
    {
      label: 'Collection Rate',
      value: metrics ? `${metrics.collectionRate.toFixed(1)}%` : '—',
      sub: metrics
        ? `KES ${money.format(metrics.totalCollected)} collected`
        : 'Waiting for finance data',
      icon: TrendingUp,
      color: '#FFC107',
    },
    {
      label: 'Total Arrears',
      value: metrics ? `KES ${money.format(metrics.totalArrears)}` : '—',
      sub: metrics ? `${metrics.overduePlotCount} plots overdue` : 'Waiting for finance data',
      icon: FileText,
      color: '#E53935',
    },
    {
      label: 'Open Resolutions',
      value: String(openResolutions.length),
      sub: 'Pending vote',
      icon: Gavel,
      color: '#013220',
    },
    {
      label: 'Next Meeting',
      value: nextMeeting
        ? new Date(nextMeeting.date).toLocaleDateString('en-KE', { day: 'numeric', month: 'short' })
        : '—',
      sub: nextMeeting ? nextMeeting.title : 'No meeting scheduled',
      icon: Calendar,
      color: '#35A839',
    },
  ];

  const kpiSource: typeof kpiCards = kpiCards;

  return (
    <AppLayout activeRoute="/board-portal">
      <PageTransition>
        <RouteGuard requiredPortal="board">
          <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold text-foreground">Board Portal</h1>
                <p className="text-sm text-muted-foreground mt-0.5">
                  Governance, meetings, resolutions &amp; collection performance
                </p>
              </div>
              <Badge variant={loadError ? 'destructive' : 'outline'} className="text-xs">
                {loadError ? 'Backend unavailable' : 'Live governance data'}
              </Badge>
            </div>

            {/* KPI Cards */}
            <motion.div
              className="grid grid-cols-2 lg:grid-cols-4 gap-4"
              variants={containerVariants}
              initial="hidden"
              animate="visible"
            >
              {kpiSource.map(card => {
                const Icon = card.icon;
                return (
                  <motion.div key={card.label} variants={cardVariants} whileHover={{ y: -2 }}>
                    <Card>
                      <CardContent className="p-5">
                        <div
                          className="w-9 h-9 rounded-lg flex items-center justify-center mb-3"
                          style={{ backgroundColor: `${card.color}20` }}
                        >
                          <Icon size={18} style={{ color: card.color }} />
                        </div>
                        <p className="metric-label mb-1">{card.label}</p>
                        <p className="text-2xl font-bold font-tabular text-foreground">
                          {card.value}
                        </p>
                        <p className="text-xs text-muted-foreground mt-1">{card.sub}</p>
                      </CardContent>
                    </Card>
                  </motion.div>
                );
              })}
            </motion.div>

            {/* Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Collection Performance</CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <ResponsiveContainer width="100%" height={220}>
                    <AreaChart data={financeCharts.levy.slice(-6)}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                      <XAxis dataKey="week" tick={{ fontSize: 11 }} />
                      <YAxis
                        tick={{ fontSize: 11 }}
                        tickFormatter={v => `${(v / 1000).toFixed(0)}K`}
                      />
                      <Tooltip formatter={(v: number) => `KES ${v.toLocaleString()}`} />
                      <Area
                        type="monotone"
                        dataKey="collected"
                        stroke="#35A839"
                        fill="#35A83920"
                        name="Collected"
                      />
                      <Area
                        type="monotone"
                        dataKey="billed"
                        stroke="#013220"
                        fill="#01322010"
                        name="Billed"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Revenue vs Expenses</CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <ResponsiveContainer width="100%" height={220}>
                    <BarChart data={financeCharts.monthly}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                      <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                      <YAxis
                        tick={{ fontSize: 11 }}
                        tickFormatter={v => `${(v / 1000).toFixed(0)}K`}
                      />
                      <Tooltip formatter={(v: number) => `KES ${v.toLocaleString()}`} />
                      <Legend />
                      <Bar dataKey="revenue" fill="#35A839" name="Revenue" radius={[3, 3, 0, 0]} />
                      <Bar
                        dataKey="expenses"
                        fill="#E53935"
                        name="Expenses"
                        radius={[3, 3, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </div>

            {/* Meetings & Resolutions */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between pb-3">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Calendar size={16} style={{ color: 'var(--accent)' }} /> Meetings
                  </CardTitle>
                  <Button size="sm">+ Schedule</Button>
                </CardHeader>
                <CardContent className="pt-0">
                  {loading ? (
                    <div className="space-y-3">
                      {[1, 2, 3].map(i => (
                        <Skeleton key={i} className="h-16 w-full" />
                      ))}
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {meetings.map(m => (
                        <motion.div
                          key={m.id}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          className="p-3 rounded-lg border border-border hover:bg-muted/30 transition-colors"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div className="min-w-0">
                              <p className="text-sm font-semibold text-foreground truncate">
                                {m.title}
                              </p>
                              <p className="text-xs text-muted-foreground mt-0.5">
                                {new Date(m.date).toLocaleDateString('en-KE', {
                                  day: 'numeric',
                                  month: 'short',
                                  year: 'numeric',
                                })}
                              </p>
                            </div>
                            <MeetingStatusBadge status={m.status} />
                          </div>
                          {m.agenda.length > 0 && (
                            <div className="mt-2 flex flex-wrap gap-1">
                              {m.agenda.slice(0, 2).map(a => (
                                <span
                                  key={a}
                                  className="text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground"
                                >
                                  {a}
                                </span>
                              ))}
                              {m.agenda.length > 2 && (
                                <span className="text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground">
                                  +{m.agenda.length - 2} more
                                </span>
                              )}
                            </div>
                          )}
                        </motion.div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between pb-3">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Gavel size={16} style={{ color: 'var(--accent)' }} /> Resolutions
                  </CardTitle>
                  <Button size="sm">+ New</Button>
                </CardHeader>
                <CardContent className="pt-0">
                  {loading ? (
                    <div className="space-y-3">
                      {[1, 2, 3].map(i => (
                        <Skeleton key={i} className="h-20 w-full" />
                      ))}
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {resolutions.map(r => (
                        <motion.div
                          key={r.id}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          className="p-3 rounded-lg border border-border hover:bg-muted/30 transition-colors"
                        >
                          <div className="flex items-start justify-between gap-2 mb-2">
                            <p className="text-sm font-semibold text-foreground leading-snug">
                              {r.title}
                            </p>
                            <ResolutionStatusBadge status={r.status} />
                          </div>
                          <p className="text-xs text-muted-foreground line-clamp-2">
                            {r.description}
                          </p>
                          {r.status === 'voting' && (
                            <div className="flex gap-2 mt-2">
                              <Button variant="accent" size="sm" className="text-xs py-1 px-3 h-7">
                                <CheckCircle size={11} /> Vote For
                              </Button>
                              <Button
                                variant="destructive"
                                size="sm"
                                className="text-xs py-1 px-3 h-7"
                              >
                                <XCircle size={11} /> Vote Against
                              </Button>
                            </div>
                          )}
                          {(r.status === 'approved' || r.status === 'rejected') && (
                            <div className="flex items-center gap-3 mt-2">
                              <span className="text-xs text-success flex items-center gap-1">
                                <CheckCircle size={11} /> {r.votesFor} For
                              </span>
                              <span className="text-xs text-danger flex items-center gap-1">
                                <XCircle size={11} /> {r.votesAgainst} Against
                              </span>
                            </div>
                          )}
                        </motion.div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Audit flags */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <Users size={16} style={{ color: 'var(--accent)' }} /> Audit Flags
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-0">
                <div className="flex items-center gap-3 p-4 rounded-lg bg-warning/10 border border-warning/20">
                  <span className="text-2xl">⚠️</span>
                  <div>
                    <p className="text-sm font-semibold text-foreground">
                      3 overdue contributions flagged for review
                    </p>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      Units A102, B204, C301 — pending board approval for penalty waiver
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </RouteGuard>
      </PageTransition>
    </AppLayout>
  );
}
