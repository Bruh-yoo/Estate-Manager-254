/**
 * Estate Manager — Member Portal Dashboard
 *
 * Redesigned with dark luminous green theme.
 * Features:
 * - Page header with greeting and quick actions
 * - KPI summary cards (responsive: 4 / 2 / 1 columns)
 * - Quick actions tiles
 * - Activity area with lists/tables
 * - Notices and emergency contact
 */
'use client';
import React, { useEffect, useState } from 'react';
import AppLayout from '@/components/AppLayout';
import { RouteGuard } from '@/components/auth/RouteGuard';
import {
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
  TrendingUp,
  DollarSign,
  Home,
  Eye,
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
import { cn } from '@/lib/utils';
import RecordPaymentModal from '@/app/financial-management/components/RecordPaymentModal';
import LogMaintenanceModal from './components/LogMaintenanceModal';
import Link from 'next/link';

import { Variants } from 'framer-motion';

// Animation variants
const containerVariants: Variants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.1 } },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3, ease: 'easeOut' as const } },
};

// Quick Actions configuration
const QUICK_ACTIONS = [
  {
    id: 'pay',
    label: 'Pay Contribution',
    description: 'Make a payment via M-Pesa',
    icon: DollarSign,
    emphasized: true,
  },
  {
    id: 'maintenance',
    label: 'Log Maintenance',
    description: 'Report an issue',
    icon: Wrench,
  },
  {
    id: 'visitor',
    label: 'Register Visitor',
    description: 'Pre-register guests',
    icon: Users,
    href: '/visitor-registration',
  },
  {
    id: 'statement',
    label: 'View Statement',
    description: 'View payment history',
    icon: FileText,
    href: '/contributions',
  },
];

// Format currency as KES
function formatCurrency(amount: number): string {
  return new Intl.NumberFormat('en-KE', {
    style: 'currency',
    currency: 'KES',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

// Get greeting based on time
function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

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
      priority: string;
    }>
  >([]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [c, p, messages] = await Promise.all([
          contributionsApi.list(0, 10),
          paymentsApi.list(0, 10),
          user?.id
            ? communicationsApi.listMessages({ channel: 'in_app', limit: 10 })
            : Promise.resolve({ items: [], total: 0 }),
        ]);

        setContributions(c);
        setPayments(p);
        setNotices(
          messages.items.map(m => ({
            id: String(m.id),
            title: m.subject ?? 'Estate Notice',
            body: m.content,
            publishedDate: new Date(m.created_at).toLocaleDateString('en-KE'),
            priority: m.status === 'failed' ? 'urgent' : 'normal',
          }))
        );
        setApiError(false);
      } catch {
        setApiError(true);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [user?.id]);

  const displayName = user ? `${user.first_name} ${user.last_name}`.trim() : 'Member';
  const totalDue = contributions
    .filter(c => c.status !== 'paid')
    .reduce((sum, c) => sum + c.amount_due, 0);
  const totalPaid = payments.reduce((sum, p) => sum + p.amount, 0);
  const pendingCount = contributions.filter(c => c.status === 'pending').length;

  // KPI Cards data
  const kpiCards = [
    {
      id: 'kpi-due',
      label: 'Amount Due',
      value: loading ? null : apiError ? null : totalDue,
      formattedValue: loading ? '...' : apiError ? 'Unavailable' : formatCurrency(totalDue),
      sub: 'Current balance',
      icon: AlertCircle,
      status: totalDue > 0 ? 'warning' : 'success',
    },
    {
      id: 'kpi-paid',
      label: 'Total Paid',
      value: loading ? null : totalPaid,
      formattedValue: loading ? '...' : apiError ? 'Unavailable' : formatCurrency(totalPaid),
      sub: 'This year',
      icon: CheckCircle,
      status: 'success' as const,
    },
    {
      id: 'kpi-pending',
      label: 'Pending',
      value: loading ? null : pendingCount,
      formattedValue: loading ? '...' : String(pendingCount),
      sub: 'Contributions',
      icon: Clock,
      status: 'default' as const,
    },
    {
      id: 'kpi-plot',
      label: 'Plot Status',
      value: 'Active',
      formattedValue: 'Active',
      sub: 'Membership current',
      icon: Home,
      status: 'success' as const,
      pulse: true,
    },
  ];

  // Loading skeleton for KPIs
  const LoadingSkeleton = () => (
    <div className="space-y-3">
      {[1, 2, 3, 4].map(i => (
        <div key={i} className="h-28 rounded-xl">
          <Skeleton className="h-full w-full" />
        </div>
      ))}
    </div>
  );

  return (
    <AppLayout activeRoute="/member-portal">
      <PageTransition>
        <RouteGuard requiredPortal="resident">
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="space-y-6"
          >
            {/* ========================================
                PAGE HEADER
                ======================================== */}
            <motion.div
              variants={itemVariants}
              className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4"
            >
              <div>
                <p className="text-[var(--text-muted)] text-sm">{getGreeting()},</p>
                <h1 className="text-2xl sm:text-3xl font-bold text-[var(--text-primary)]">
                  {displayName}
                </h1>
                <p className="text-sm text-[var(--text-secondary)] mt-1">
                  Member since {new Date().getFullYear()}
                </p>
              </div>
              <div className="flex-shrink-0">
                <Button
                  onClick={() => setShowPaymentModal(true)}
                  className="w-full sm:w-auto gap-2"
                >
                  <DollarSign size={18} />
                  Pay Contribution
                </Button>
              </div>
            </motion.div>

            {/* ========================================
                KPI SUMMARY CARDS
                ======================================== */}
            <motion.div variants={itemVariants}>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {loading ? (
                  <>
                    {[1, 2, 3, 4].map(i => (
                      <Card key={i} className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
                        <CardContent className="p-5">
                          <Skeleton className="h-4 w-20 mb-3" />
                          <Skeleton className="h-8 w-32 mb-2" />
                          <Skeleton className="h-3 w-24" />
                        </CardContent>
                      </Card>
                    ))}
                  </>
                ) : apiError ? (
                  <div className="col-span-full text-center py-8">
                    <p className="text-[var(--text-muted)]">Unable to load data</p>
                    <Button variant="outline" size="sm" className="mt-2">
                      Retry
                    </Button>
                  </div>
                ) : (
                  kpiCards.map(card => {
                    const Icon = card.icon;
                    const statusColor = {
                      success: 'var(--success)',
                      warning: 'var(--warning)',
                      danger: 'var(--danger)',
                      default: 'var(--text-muted)',
                    }[card.status];

                    return (
                      <Card
                        key={card.id}
                        className="bg-[var(--bg-card)] border-[var(--border-subtle)] card-hover"
                      >
                        <CardContent className="p-5">
                          <div className="flex items-start justify-between mb-2">
                            <div
                              className="w-9 h-9 rounded-lg flex items-center justify-center"
                              style={{ backgroundColor: 'var(--accent-soft)' }}
                            >
                              <Icon size={18} style={{ color: 'var(--accent)' }} />
                            </div>
                            {card.pulse && (
                              <span className="relative flex h-2.5 w-2.5">
                                <span
                                  className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75"
                                  style={{ backgroundColor: 'var(--success)' }}
                                />
                                <span
                                  className="relative inline-flex rounded-full h-2.5 w-2.5"
                                  style={{ backgroundColor: 'var(--success)' }}
                                />
                              </span>
                            )}
                          </div>
                          <p className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider mb-1">
                            {card.label}
                          </p>
                          <p className="text-2xl font-bold font-tabular-nums text-[var(--text-primary)]">
                            {card.formattedValue}
                          </p>
                          <p className="text-xs text-[var(--text-secondary)] mt-1">{card.sub}</p>
                        </CardContent>
                      </Card>
                    );
                  })
                )}
              </div>
            </motion.div>

            {/* ========================================
                QUICK ACTIONS
                ======================================== */}
            <motion.div variants={itemVariants}>
              <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
                <CardHeader className="pb-3">
                  <CardTitle className="text-base text-[var(--text-primary)]">
                    Quick Actions
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {QUICK_ACTIONS.map(action => {
                      const Icon = action.icon;
                      const content = (
                        <>
                          <div
                            className="w-12 h-12 rounded-xl flex items-center justify-center mb-3 transition-colors"
                            style={{
                              backgroundColor: action.emphasized
                                ? 'var(--accent)'
                                : 'var(--accent-soft)',
                            }}
                          >
                            <Icon
                              size={24}
                              style={{
                                color: action.emphasized ? 'var(--bg-base)' : 'var(--accent)',
                              }}
                            />
                          </div>
                          <span className="text-sm font-semibold text-[var(--text-primary)] text-center">
                            {action.label}
                          </span>
                          <span className="text-xs text-[var(--text-muted)] text-center mt-1">
                            {action.description}
                          </span>
                        </>
                      );

                      if (action.href) {
                        return (
                          <motion.div
                            key={action.id}
                            whileHover={{ y: -2 }}
                            whileTap={{ scale: 0.98 }}
                          >
                            <Link
                              href={action.href}
                              className={cn(
                                'flex flex-col items-center p-4 rounded-xl border border-[var(--border-subtle)] transition-all duration-150',
                                'hover:border-[var(--accent)] hover:bg-[var(--accent-soft)]',
                                'no-underline'
                              )}
                            >
                              {content}
                            </Link>
                          </motion.div>
                        );
                      }

                      return (
                        <motion.button
                          key={action.id}
                          type="button"
                          whileHover={{ y: -2 }}
                          whileTap={{ scale: 0.98 }}
                          onClick={() =>
                            action.id === 'pay'
                              ? setShowPaymentModal(true)
                              : action.id === 'maintenance'
                                ? setShowMaintenanceModal(true)
                                : undefined
                          }
                          className={cn(
                            'flex flex-col items-center p-4 rounded-xl border border-[var(--border-subtle)] transition-all duration-150',
                            action.emphasized
                              ? 'bg-[var(--accent)] border-[var(--accent)]'
                              : 'hover:border-[var(--accent)] hover:bg-[var(--accent-soft)]'
                          )}
                        >
                          {content}
                        </motion.button>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* ========================================
                ACTIVITY AREA (2-column layout)
                ======================================== */}
            <motion.div variants={itemVariants}>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Contributions */}
                <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
                  <CardHeader className="flex flex-row items-center justify-between pb-3">
                    <CardTitle className="text-base text-[var(--text-primary)]">
                      Contributions
                    </CardTitle>
                    <Link
                      href="/contributions"
                      className="text-xs font-medium text-[var(--accent)] hover:underline flex items-center gap-1"
                    >
                      View all <ArrowRight size={12} />
                    </Link>
                  </CardHeader>
                  <CardContent className="pt-0">
                    {loading ? (
                      <div className="space-y-3">
                        {[1, 2, 3].map(i => (
                          <Skeleton key={i} className="h-14 w-full rounded-lg" />
                        ))}
                      </div>
                    ) : apiError || contributions.length === 0 ? (
                      <div className="text-center py-8">
                        <CreditCard
                          size={32}
                          className="mx-auto mb-3 text-[var(--text-muted)] opacity-50"
                        />
                        <p className="text-sm text-[var(--text-muted)]">No contributions found</p>
                        <Button
                          variant="outline"
                          size="sm"
                          className="mt-3"
                          onClick={() => setShowPaymentModal(true)}
                        >
                          Pay your first contribution
                        </Button>
                      </div>
                    ) : (
                      <div className="space-y-2">
                        {contributions.slice(0, 5).map(c => (
                          <div
                            key={c.id}
                            className="flex items-center justify-between p-3 rounded-lg border border-[var(--border-subtle)] hover:border-[var(--border-strong)] transition-colors"
                          >
                            <div className="min-w-0 flex-1">
                              <p className="text-sm font-semibold text-[var(--text-primary)]">
                                {formatCurrency(c.amount_due)}
                              </p>
                              <p className="text-xs text-[var(--text-muted)]">Due: {c.due_date}</p>
                            </div>
                            <Badge
                              variant={
                                c.status === 'paid'
                                  ? 'success'
                                  : c.status === 'overdue'
                                    ? 'destructive'
                                    : 'warning'
                              }
                              className="capitalize shrink-0"
                            >
                              {c.status}
                            </Badge>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* Payment History */}
                <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)]">
                  <CardHeader className="flex flex-row items-center justify-between pb-3">
                    <CardTitle className="text-base text-[var(--text-primary)]">
                      Payment History
                    </CardTitle>
                    <Link
                      href="/payments"
                      className="text-xs font-medium text-[var(--accent)] hover:underline flex items-center gap-1"
                    >
                      View all <ArrowRight size={12} />
                    </Link>
                  </CardHeader>
                  <CardContent className="pt-0">
                    {loading ? (
                      <div className="space-y-3">
                        {[1, 2, 3].map(i => (
                          <Skeleton key={i} className="h-14 w-full rounded-lg" />
                        ))}
                      </div>
                    ) : apiError || payments.length === 0 ? (
                      <div className="text-center py-8">
                        <CheckCircle
                          size={32}
                          className="mx-auto mb-3 text-[var(--text-muted)] opacity-50"
                        />
                        <p className="text-sm text-[var(--text-muted)]">No payments found</p>
                        <Button
                          variant="outline"
                          size="sm"
                          className="mt-3"
                          onClick={() => setShowPaymentModal(true)}
                        >
                          Make your first payment
                        </Button>
                      </div>
                    ) : (
                      <div className="space-y-2">
                        {payments.slice(0, 5).map(p => (
                          <div
                            key={p.id}
                            className="flex items-center justify-between p-3 rounded-lg border border-[var(--border-subtle)] hover:border-[var(--border-strong)] transition-colors"
                          >
                            <div className="min-w-0 flex-1">
                              <p className="text-sm font-semibold text-[var(--text-primary)]">
                                {formatCurrency(p.amount)}
                              </p>
                              <p className="text-xs text-[var(--text-muted)] capitalize">
                                {p.payment_method} • {p.payment_date}
                              </p>
                            </div>
                            <Badge variant="success" className="shrink-0">
                              {p.status}
                            </Badge>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>
            </motion.div>

            {/* ========================================
                NOTICES & EMERGENCY (wide screens: 3 columns)
                ======================================== */}
            <motion.div variants={itemVariants}>
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Notices - takes 2 columns on wide screens */}
                <Card className="lg:col-span-2 bg-[var(--bg-card)] border-[var(--border-subtle)]">
                  <CardHeader>
                    <CardTitle className="text-base text-[var(--text-primary)] flex items-center gap-2">
                      <Bell size={16} style={{ color: 'var(--accent)' }} />
                      Estate Notices
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="pt-0">
                    {notices.length === 0 ? (
                      <p className="text-sm text-[var(--text-muted)] text-center py-4">
                        No estate notices at this time.
                      </p>
                    ) : (
                      <div className="space-y-3">
                        {notices.slice(0, 3).map(notice => (
                          <div
                            key={notice.id}
                            className="p-3 rounded-lg border border-[var(--border-subtle)]"
                          >
                            <div className="flex items-start gap-3">
                              <span className="text-sm flex-shrink-0 mt-0.5" aria-hidden="true">
                                {notice.priority === 'urgent' ? (
                                  <span className="w-2 h-2 rounded-full bg-[var(--danger)] inline-block" />
                                ) : (
                                  <span className="w-2 h-2 rounded-full bg-[var(--accent)] inline-block" />
                                )}
                              </span>
                              <div className="min-w-0 flex-1">
                                <p className="text-sm font-medium text-[var(--text-primary)]">
                                  {notice.title}
                                </p>
                                <p className="text-xs text-[var(--text-muted)] mt-0.5 line-clamp-2">
                                  {notice.body}
                                </p>
                                <p className="text-xs text-[var(--text-muted)] mt-1">
                                  {notice.publishedDate}
                                </p>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* Emergency Contact */}
                <Card
                  className="bg-[var(--bg-card)] border-[var(--border-subtle)]"
                  style={{ borderLeft: '4px solid var(--danger)' }}
                >
                  <CardContent className="p-5 flex items-center gap-4">
                    <div
                      className="w-12 h-12 rounded-full flex items-center justify-center flex-shrink-0"
                      style={{ backgroundColor: 'var(--danger)/20' }}
                    >
                      <Phone size={20} style={{ color: 'var(--danger)' }} />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-[var(--text-primary)]">
                        Estate Emergency
                      </p>
                      <p className="text-xs text-[var(--text-muted)]">+254 700 SILVER (745837)</p>
                      <p className="text-xs text-[var(--text-muted)]">24/7 Support</p>
                    </div>
                  </CardContent>
                </Card>
              </div>
            </motion.div>
          </motion.div>
        </RouteGuard>
      </PageTransition>

      {/* Modals */}
      {showPaymentModal && (
        <RecordPaymentModal
          onClose={() => {
            setShowPaymentModal(false);
            contributionsApi
              .list(0, 10)
              .then(setContributions)
              .catch(() => undefined);
            paymentsApi
              .list(0, 10)
              .then(setPayments)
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
