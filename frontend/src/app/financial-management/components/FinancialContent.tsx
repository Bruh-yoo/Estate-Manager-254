/**
 * SilverBirch Estate Manager — Financial Management
 * Live KPIs from /finance/summary + contributions/payments
 */
'use client';
import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Download,
  Plus,
  Search,
  Filter,
  DollarSign,
  TrendingDown,
  AlertCircle,
  Receipt,
} from 'lucide-react';
import { financeApi } from '@/lib/api/finance';
import type { TransactionType } from '@/types';
import StatusBadge from '@/components/ui/StatusBadge';
import EmptyState from '@/components/ui/EmptyState';
import { toast } from 'sonner';
import dynamic from 'next/dynamic';
import RecordPaymentModal from './RecordPaymentModal';
import { motion } from 'framer-motion';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import PageTransition from '@/components/ui/PageTransition';

const FinancialCharts = dynamic(() => import('./FinancialCharts'), {
  ssr: false,
  loading: () => (
    <Card>
      <CardContent className="p-5 space-y-3">
        <Skeleton className="h-4 w-1/4" />
        <Skeleton className="h-[200px] w-full" />
      </CardContent>
    </Card>
  ),
});

const CollectionArrearsCharts = dynamic(() => import('./CollectionArrearsCharts'), {
  ssr: false,
  loading: () => (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <Skeleton className="h-[280px] w-full" />
      <Skeleton className="h-[280px] w-full" />
    </div>
  ),
});

const TYPE_FILTERS: { key: 'all' | TransactionType; label: string }[] = [
  { key: 'all', label: 'All' },
  { key: 'levy', label: 'Levies' },
  { key: 'payment', label: 'Payments' },
  { key: 'expense', label: 'Expenses' },
  { key: 'penalty', label: 'Penalties' },
];

const TYPE_LABELS: Record<TransactionType, string> = {
  levy: 'Levy',
  payment: 'Payment',
  expense: 'Expense',
  credit: 'Credit',
  penalty: 'Penalty',
};

const TYPE_BADGE_VARIANT: Record<
  TransactionType,
  'info' | 'success' | 'destructive' | 'accent' | 'warning'
> = {
  levy: 'info',
  payment: 'success',
  expense: 'destructive',
  credit: 'accent',
  penalty: 'warning',
};

const fmtKes = (n: number) => `KES ${Math.round(n).toLocaleString()}`;

const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.08 } },
};

const cardVariants = {
  hidden: { opacity: 0, y: 16, scale: 0.97 },
  visible: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.3, ease: 'easeOut' as const } },
};

export default function FinancialContent() {
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<'all' | TransactionType>('all');
  const [paymentModal, setPaymentModal] = useState(false);

  const {
    data: metrics,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ['finance-metrics'],
    queryFn: () => financeApi.getLevyMetrics(),
    staleTime: 60_000,
  });

  const transactions = metrics?.transactions ?? [];

  const filtered = useMemo(() => {
    return transactions.filter(t => {
      const matchSearch =
        t.unitNumber.toLowerCase().includes(search.toLowerCase()) ||
        t.tenantName.toLowerCase().includes(search.toLowerCase()) ||
        t.reference.toLowerCase().includes(search.toLowerCase());
      const matchType = typeFilter === 'all' || t.type === typeFilter;
      return matchSearch && matchType;
    });
  }, [transactions, search, typeFilter]);

  const monthLabel = new Date().toLocaleDateString('en-KE', { month: 'short', year: 'numeric' });

  const kpiCards = metrics
    ? [
        {
          id: 'fin-billed',
          label: `Total Billed (${monthLabel})`,
          value: fmtKes(metrics.totalBilled),
          icon: Receipt,
          borderColor: 'var(--primary)',
        },
        {
          id: 'fin-collected',
          label: `Collected (${monthLabel})`,
          value: fmtKes(metrics.totalCollected),
          icon: DollarSign,
          borderColor: 'var(--success)',
        },
        {
          id: 'fin-arrears',
          label: 'Outstanding Arrears',
          value: fmtKes(metrics.totalArrears),
          icon: AlertCircle,
          borderColor: 'var(--danger)',
        },
        {
          id: 'fin-expenses',
          label: 'Expenses MTD',
          value: fmtKes(metrics.expensesMtd),
          icon: TrendingDown,
          borderColor: 'var(--warning)',
        },
      ]
    : [];

  return (
    <PageTransition>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Financial Management</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Levy billing, payments, arrears &amp; expense tracking
            </p>
          </div>
          <div className="flex items-center gap-2">
            {metrics && (
              <Badge variant={metrics.usingFallback ? 'secondary' : 'outline'} className="text-xs">
                {metrics.usingFallback
                  ? 'Demo fallback — backend unavailable'
                  : metrics.summary
                    ? 'Live GL summary + levy data'
                    : 'Live levy data'}
              </Badge>
            )}
            <Button
              variant="outline"
              size="sm"
              onClick={() => toast.success('Statement export started')}
            >
              <Download size={15} /> Export Statement
            </Button>
            <Button size="sm" onClick={() => setPaymentModal(true)}>
              <Plus size={15} /> Record Payment
            </Button>
          </div>
        </div>

        {isError && (
          <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive flex items-center justify-between">
            <span>Could not load financial data.</span>
            <Button variant="outline" size="sm" onClick={() => refetch()}>
              Retry
            </Button>
          </div>
        )}

        <motion.div
          className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          {isLoading
            ? Array.from({ length: 4 }).map((_, i) => (
                <Card key={`sk-${i}`}>
                  <CardContent className="p-5">
                    <Skeleton className="h-9 w-9 mb-3" />
                    <Skeleton className="h-3 w-24 mb-2" />
                    <Skeleton className="h-8 w-32" />
                  </CardContent>
                </Card>
              ))
            : kpiCards.map(card => {
                const Icon = card.icon;
                return (
                  <motion.div key={card.id} variants={cardVariants} whileHover={{ y: -2 }}>
                    <Card style={{ borderLeft: `4px solid ${card.borderColor}` }}>
                      <CardContent className="p-5">
                        <div className="w-9 h-9 rounded-lg flex items-center justify-center mb-3 bg-muted">
                          <Icon size={17} className="text-foreground" />
                        </div>
                        <p className="metric-label mb-1">{card.label}</p>
                        <p className="text-2xl font-bold font-tabular text-foreground">
                          {card.value}
                        </p>
                        {metrics && card.id === 'fin-collected' && (
                          <p className="text-xs text-muted-foreground mt-1">
                            {metrics.collectionRate.toFixed(1)}% collection rate
                          </p>
                        )}
                      </CardContent>
                    </Card>
                  </motion.div>
                );
              })}
        </motion.div>

        {metrics && (
          <>
            <CollectionArrearsCharts
              levyTrend={metrics.levyTrend}
              arrearsAging={metrics.arrearsAging}
              collectionRate={metrics.collectionRate}
              totalArrears={metrics.totalArrears}
            />
            <FinancialCharts
              monthlyData={metrics.monthlyRevenueExpenses}
              expenseBreakdown={metrics.summary?.accounts
                .filter(a => a.account_type === 'expense' && a.closing_balance > 0)
                .slice(0, 5)
                .map((a, i) => ({
                  name: a.account_name,
                  value: a.closing_balance,
                  color: ['var(--accent)', 'var(--primary)', '#16A34A', '#7C3AED', '#2563EB'][
                    i % 5
                  ],
                }))}
            />
          </>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Arrears Aging Analysis</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            {isLoading ? (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {[1, 2, 3].map(i => (
                  <Skeleton key={i} className="h-24 w-full rounded-xl" />
                ))}
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {(metrics?.arrearsAging ?? []).map(bucket => (
                  <div key={bucket.id} className="bg-muted rounded-xl p-4">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm font-semibold text-foreground">{bucket.label}</span>
                      <Badge variant={bucket.badgeVariant}>
                        {bucket.units} unit{bucket.units !== 1 ? 's' : ''}
                      </Badge>
                    </div>
                    <p className="text-xl font-bold font-tabular text-foreground">
                      {fmtKes(bucket.amount)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="overflow-hidden">
          <div className="flex flex-col sm:flex-row gap-3 p-4 border-b border-border">
            <div className="relative flex-1">
              <Search
                size={15}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
              />
              <Input
                type="search"
                value={search}
                onChange={e => setSearch(e.target.value)}
                placeholder="Search by unit, tenant or reference…"
                className="pl-9"
              />
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              <Filter size={15} className="text-muted-foreground" />
              {TYPE_FILTERS.map(f => (
                <button
                  key={`tf-${f.key}`}
                  onClick={() => setTypeFilter(f.key)}
                  className={[
                    'px-3 py-1.5 text-xs font-semibold rounded-lg transition-all duration-150',
                    typeFilter === f.key
                      ? 'bg-primary text-white'
                      : 'bg-muted text-muted-foreground hover:bg-border',
                  ].join(' ')}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          <div className="overflow-x-auto scrollbar-thin">
            <table className="w-full text-sm min-w-[800px]">
              <thead>
                <tr className="border-b border-border bg-muted/50">
                  {[
                    'Date',
                    'Unit',
                    'Tenant',
                    'Type',
                    'Description',
                    'Amount',
                    'Balance',
                    'Status',
                    'Reference',
                  ].map(h => (
                    <th
                      key={`fth-${h}`}
                      className="px-4 py-3 text-left text-xs font-semibold text-muted-foreground uppercase tracking-wider whitespace-nowrap"
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {isLoading ? (
                  Array.from({ length: 5 }).map((_, i) => (
                    <tr key={`sk-row-${i}`}>
                      <td colSpan={9} className="px-4 py-3">
                        <Skeleton className="h-4 w-full" />
                      </td>
                    </tr>
                  ))
                ) : filtered.length === 0 ? (
                  <tr>
                    <td colSpan={9}>
                      <EmptyState
                        icon={DollarSign}
                        title="No transactions found"
                        description="No transactions match your current filters."
                      />
                    </td>
                  </tr>
                ) : (
                  filtered.map(txn => (
                    <motion.tr
                      key={txn.id}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="hover:bg-muted/40 transition-colors group"
                    >
                      <td className="px-4 py-3 font-tabular text-muted-foreground whitespace-nowrap">
                        {txn.date}
                      </td>
                      <td className="px-4 py-3 font-bold text-primary">{txn.unitNumber}</td>
                      <td className="px-4 py-3 text-foreground whitespace-nowrap">
                        {txn.tenantName}
                      </td>
                      <td className="px-4 py-3">
                        <Badge variant={TYPE_BADGE_VARIANT[txn.type]}>
                          {TYPE_LABELS[txn.type]}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-muted-foreground max-w-[200px] truncate">
                        {txn.description}
                      </td>
                      <td className="px-4 py-3 font-tabular font-semibold">
                        <span
                          className={
                            txn.type === 'payment'
                              ? 'text-success'
                              : txn.type === 'expense'
                                ? 'text-danger'
                                : 'text-foreground'
                          }
                        >
                          {txn.type === 'expense' ? '-' : ''}
                          {fmtKes(Math.abs(txn.amount))}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-tabular font-semibold">
                        <span className={txn.balance > 0 ? 'text-danger' : 'text-success'}>
                          {txn.balance > 0 ? fmtKes(txn.balance) : '—'}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge type="payment" value={txn.status} />
                      </td>
                      <td className="px-4 py-3 font-tabular text-xs text-muted-foreground whitespace-nowrap">
                        {txn.reference}
                      </td>
                    </motion.tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {metrics && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-border bg-muted/30">
              <span className="text-xs text-muted-foreground">
                Showing {filtered.length} of {transactions.length} transactions
              </span>
              <span className="text-xs font-semibold text-muted-foreground">
                Net:{' '}
                <span className="text-foreground font-bold font-tabular">
                  {fmtKes(metrics.netIncome)}
                </span>
              </span>
            </div>
          )}
        </Card>

        {paymentModal && (
          <RecordPaymentModal
            onClose={() => {
              setPaymentModal(false);
              refetch();
            }}
          />
        )}
      </div>
    </PageTransition>
  );
}
