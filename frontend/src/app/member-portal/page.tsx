/**
 * SilverBirch Estate Manager — Member Portal
 * Updated: shadcn/ui components + Framer Motion animations
 */
'use client';
import React, { useEffect, useState } from 'react';
import AppLayout from '@/components/AppLayout';
import {
  Home,
  CreditCard,
  Wrench,
  Users,
  FileText,
  Bell,
  CheckCircle,
  Clock,
  AlertCircle,
  ArrowRight,
  Phone,
} from 'lucide-react';
import { useAuthStore } from '@/store/authStore';
import { contributionsApi } from '@/lib/api/contributions';
import { paymentsApi } from '@/lib/api/payments';
import { communicationsApi } from '@/lib/api/communications';
import type { ContributionResponse, PaymentResponse } from '@/types';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import PageTransition from '@/components/ui/PageTransition';
import Icon from '@/components/ui/AppIcon';
import RecordPaymentModal from '@/app/financial-management/components/RecordPaymentModal';
import LogMaintenanceModal from './components/LogMaintenanceModal';
import Link from 'next/link';

const QUICK_ACTIONS = [
  { id: 'pay', label: 'Pay Contribution', icon: CreditCard, color: '#4ADE00' },
  { id: 'maintenance', label: 'Log Maintenance', icon: Wrench, color: '#F59E0B' },
  {
    id: 'visitor',
    label: 'Register Visitor',
    icon: Users,
    color: '#0A1F0A',
    href: '/visitor-registration',
  },
  {
    id: 'statement',
    label: 'View Statement',
    icon: FileText,
    color: '#3B82F6',
    href: '/contributions',
  },
] as const;

const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.08 } },
};
const cardVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export default function MemberPortalPage() {
  const { user } = useAuthStore();
  const [contributions, setContributions] = useState<ContributionResponse[]>([]);
  const [payments, setPayments] = useState<PaymentResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState(false);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [showMaintenanceModal, setShowMaintenanceModal] = useState(false);
  const [notices, setNotices] = useState<
    Array<{
      id: string;
      title: string;
      body: string;
      publishedDate: string;
      publishedBy: string;
      priority: string;
    }>
  >([]);

  useEffect(() => {
    Promise.all([
      contributionsApi.list({ skip: 0, limit: 10 }),
      paymentsApi.list({ skip: 0, limit: 10 }),
      user?.id
        ? communicationsApi.listMessages({ channel: 'in_app', limit: 10 })
        : Promise.resolve({ items: [], total: 0 }),
    ])
      .then(([c, p, messages]) => {
        setContributions(c);
        setPayments(p);
        setNotices(
          messages.items.map(m => ({
            id: String(m.id),
            title: m.subject ?? 'Estate Notice',
            body: m.content,
            publishedDate: new Date(m.created_at).toLocaleDateString('en-KE'),
            publishedBy: 'Estate Office',
            priority: m.status === 'failed' ? 'urgent' : 'normal',
          }))
        );
        setApiError(false);
        setLoading(false);
      })
      .catch(() => {
        setApiError(true);
        setLoading(false);
      });
  }, [user?.id]);

  const displayName = user ? `${user.first_name} ${user.last_name}`.trim() : 'Member';
  const totalDue = contributions
    .filter(c => c.status !== 'paid')
    .reduce((s, c) => s + c.amount_due, 0);
  const totalPaid = payments.reduce((s, p) => s + p.amount, 0);

  const kpiCards = [
    {
      id: 'kpi-due',
      label: 'Amount Due',
      value: loading ? '…' : apiError ? 'N/A' : `KES ${totalDue.toLocaleString()}`,
      sub: 'Current balance',
      icon: AlertCircle,
      bg: '#FFEBEE',
      color: 'var(--danger)',
    },
    {
      id: 'kpi-paid',
      label: 'Total Paid',
      value: loading ? '…' : apiError ? 'N/A' : `KES ${totalPaid.toLocaleString()}`,
      sub: 'This year',
      icon: CheckCircle,
      bg: '#F1F8F1',
      color: 'var(--success)',
    },
    {
      id: 'kpi-pending',
      label: 'Pending',
      value: loading ? '…' : String(contributions.filter(c => c.status === 'pending').length),
      sub: 'Contributions',
      icon: Clock,
      bg: '#FFFDE7',
      color: 'var(--warning)',
    },
    {
      id: 'kpi-plot',
      label: 'Plot Status',
      value: 'Active',
      sub: 'Membership current',
      icon: Home,
      bg: '#E3F2FD',
      color: '#1565C0',
    },
  ];

  return (
    <AppLayout activeRoute="/member-portal">
      <PageTransition>
        <div className="space-y-6">
          {/* Welcome header */}
          <motion.div
            initial={{ opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4 }}
            className="rounded-2xl p-6 text-white relative overflow-hidden gradient-primary"
          >
            <div className="blob-primary absolute inset-0 pointer-events-none" />
            <div className="relative z-10">
              <p className="text-white/70 text-sm mb-1">Welcome back</p>
              <h1 className="text-2xl font-bold">{displayName}</h1>
              <p className="text-white/60 text-sm mt-1">
                SilverBirch Estate Manager — Member Portal
              </p>
            </div>
          </motion.div>

          {/* KPI Cards */}
          <motion.div
            className="grid grid-cols-2 lg:grid-cols-4 gap-4"
            variants={containerVariants}
            initial="hidden"
            animate="visible"
          >
            {kpiCards.map(card => {
              const Icon = card.icon;
              return (
                <motion.div key={card.id} variants={cardVariants} whileHover={{ y: -2 }}>
                  <Card>
                    <CardContent className="p-5">
                      <div
                        className="w-9 h-9 rounded-lg flex items-center justify-center mb-3"
                        style={{ backgroundColor: card.bg }}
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

          {/* Quick Actions */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Quick Actions</CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {QUICK_ACTIONS.map(action => {
                  const Icon = action.icon;
                  const content = (
                    <>
                      <div
                        className="w-10 h-10 rounded-xl flex items-center justify-center"
                        style={{ backgroundColor: `${action.color}20` }}
                      >
                        <Icon size={20} style={{ color: action.color }} />
                      </div>
                      <span className="text-xs font-semibold text-foreground text-center">
                        {action.label}
                      </span>
                    </>
                  );

                  if (action.id === 'pay') {
                    return (
                      <motion.button
                        key={action.label}
                        type="button"
                        onClick={() => setShowPaymentModal(true)}
                        whileHover={{ scale: 1.03, y: -2 }}
                        whileTap={{ scale: 0.97 }}
                        className="flex flex-col items-center gap-2 p-4 rounded-xl border border-border hover:border-accent transition-all duration-150"
                      >
                        {content}
                      </motion.button>
                    );
                  }

                  if (action.id === 'maintenance') {
                    return (
                      <motion.button
                        key={action.label}
                        type="button"
                        onClick={() => setShowMaintenanceModal(true)}
                        whileHover={{ scale: 1.03, y: -2 }}
                        whileTap={{ scale: 0.97 }}
                        className="flex flex-col items-center gap-2 p-4 rounded-xl border border-border hover:border-accent transition-all duration-150"
                      >
                        {content}
                      </motion.button>
                    );
                  }

                  return (
                    <motion.div
                      key={action.label}
                      whileHover={{ scale: 1.03, y: -2 }}
                      whileTap={{ scale: 0.97 }}
                    >
                      <Link
                        href={'href' in action ? action.href : '#'}
                        className="flex flex-col items-center gap-2 p-4 rounded-xl border border-border hover:border-accent transition-all duration-150 no-underline"
                      >
                        {content}
                      </Link>
                    </motion.div>
                  );
                })}
              </div>
            </CardContent>
          </Card>

          {/* Contributions & Payments */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-3">
                <CardTitle className="text-base">Contributions</CardTitle>
                <Button variant="ghost" size="sm" className="text-accent h-7 text-xs">
                  View all <ArrowRight size={12} />
                </Button>
              </CardHeader>
              <CardContent className="pt-0">
                {loading ? (
                  <div className="space-y-3">
                    {[1, 2, 3].map(i => (
                      <Skeleton key={i} className="h-14 w-full" />
                    ))}
                  </div>
                ) : apiError || contributions.length === 0 ? (
                  <div className="text-center py-8 text-muted-foreground">
                    <CreditCard size={32} className="mx-auto mb-2 opacity-30" />
                    <p className="text-sm">No contributions found</p>
                    <p className="text-xs mt-1">Connect to backend to see live data</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {contributions.slice(0, 5).map(c => (
                      <div
                        key={c.id}
                        className="flex items-center justify-between p-3 rounded-lg border border-border"
                      >
                        <div>
                          <p className="text-sm font-semibold text-foreground">
                            KES {c.amount_due.toLocaleString()}
                          </p>
                          <p className="text-xs text-muted-foreground">Due: {c.due_date}</p>
                        </div>
                        <Badge
                          variant={
                            c.status === 'paid'
                              ? 'success'
                              : c.status === 'overdue'
                                ? 'destructive'
                                : 'warning'
                          }
                          className="capitalize"
                        >
                          {c.status}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-3">
                <CardTitle className="text-base">Payment History</CardTitle>
                <Button variant="ghost" size="sm" className="text-accent h-7 text-xs">
                  View all <ArrowRight size={12} />
                </Button>
              </CardHeader>
              <CardContent className="pt-0">
                {loading ? (
                  <div className="space-y-3">
                    {[1, 2, 3].map(i => (
                      <Skeleton key={i} className="h-14 w-full" />
                    ))}
                  </div>
                ) : apiError || payments.length === 0 ? (
                  <div className="text-center py-8 text-muted-foreground">
                    <CheckCircle size={32} className="mx-auto mb-2 opacity-30" />
                    <p className="text-sm">No payments found</p>
                    <p className="text-xs mt-1">Connect to backend to see live data</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {payments.slice(0, 5).map(p => (
                      <div
                        key={p.id}
                        className="flex items-center justify-between p-3 rounded-lg border border-border"
                      >
                        <div>
                          <p className="text-sm font-semibold text-foreground">
                            KES {p.amount.toLocaleString()}
                          </p>
                          <p className="text-xs text-muted-foreground capitalize">
                            {p.payment_method} — {p.payment_date}
                          </p>
                        </div>
                        <Badge variant="success">{p.status}</Badge>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Notices */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Bell size={16} style={{ color: 'var(--accent)' }} /> Estate Notices
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              <div className="space-y-3">
                {notices.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No estate notices at this time.</p>
                ) : (
                  notices.map(notice => (
                    <div key={notice.id} className="p-3 rounded-lg border border-border">
                      <div className="flex items-start gap-3">
                        <span className="text-lg flex-shrink-0">
                          {notice.priority === 'urgent'
                            ? '🔴'
                            : notice.priority === 'normal'
                              ? '🟡'
                              : 'ℹ️'}
                        </span>
                        <div className="min-w-0">
                          <p className="text-sm font-semibold text-foreground">{notice.title}</p>
                          <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">
                            {notice.body}
                          </p>
                          <p className="text-xs text-muted-foreground mt-1">
                            {notice.publishedDate} · {notice.publishedBy}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>

          {/* Emergency Contact */}
          <Card style={{ borderLeft: '4px solid var(--danger)' }}>
            <CardContent className="p-4 flex items-center gap-4">
              <div
                className="w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0"
                style={{ backgroundColor: '#FFEBEE' }}
              >
                <Phone size={18} style={{ color: 'var(--danger)' }} />
              </div>
              <div>
                <p className="text-sm font-semibold text-foreground">Estate Emergency Line</p>
                <p className="text-xs text-muted-foreground">+254 700 SILVER (745837) — 24/7</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </PageTransition>

      {showPaymentModal && (
        <RecordPaymentModal
          onClose={() => {
            setShowPaymentModal(false);
            Promise.all([contributionsApi.list(0, 10), paymentsApi.list(0, 10)])
              .then(([c, p]) => {
                setContributions(c);
                setPayments(p);
              })
              .catch(() => undefined);
          }}
        />
      )}
      {showMaintenanceModal && (
        <LogMaintenanceModal onClose={() => setShowMaintenanceModal(false)} />
      )}
    </AppLayout>
  );
}
