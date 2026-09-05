/**
 * SilverBirch Estate Manager — Contributions Screen
 *
 * Uses React Query to fetch contributions from GET /api/v1/contributions.
 * Features: shadcn/ui DataTable, column sorting, date-range filter on due_date,
 * bulk selection, CSV export, and status filters.
 *
 * REAL endpoint: GET /contributions (Authorization: Bearer required)
 */
'use client';

import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Receipt, AlertCircle, CheckCircle2, Clock } from 'lucide-react';
import { contributionsApi } from '@/lib/api/contributions';
import type { ContributionResponse } from '@/types';
import { DataTable } from '@/components/ui/DataTable';
import type { ColumnDef } from '@/components/ui/DataTable';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import PageTransition from '@/components/ui/PageTransition';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import Icon from '@/components/ui/AppIcon';
import RecordContributionModal from './components/RecordContributionModal';

// ─── Status badge helper ──────────────────────────────────────────────────────

const STATUS_VARIANT: Record<string, 'success' | 'warning' | 'destructive' | 'secondary'> = {
  paid: 'success',
  pending: 'warning',
  overdue: 'destructive',
  partial: 'warning',
  waived: 'secondary',
};

// ─── Currency formatter ───────────────────────────────────────────────────────

const fmt = (n: number) => `KES ${n.toLocaleString()}`;

// ─── Column definitions ───────────────────────────────────────────────────────

const COLUMNS: ColumnDef<ContributionResponse>[] = [
  {
    key: 'reference_number',
    label: 'Reference',
    sortable: true,
    render: row => (
      <span className="font-mono text-xs text-primary font-bold">
        {row.reference_number ?? `CONT-${row.id}`}
      </span>
    ),
  },
  {
    key: 'member_id',
    label: 'Member ID',
    sortable: true,
    render: row => <span className="font-mono text-xs text-muted-foreground">{row.member_id}</span>,
  },
  {
    key: 'plot_id',
    label: 'Plot ID',
    sortable: true,
    render: row => (
      <span className="font-tabular text-sm text-muted-foreground">#{row.plot_id}</span>
    ),
  },
  {
    key: 'due_date',
    label: 'Due Date',
    sortable: true,
    dateField: true,
    render: row => (
      <span className="font-tabular text-sm text-foreground whitespace-nowrap">{row.due_date}</span>
    ),
  },
  {
    key: 'amount_due',
    label: 'Amount Due',
    sortable: true,
    render: row => (
      <span className="font-tabular font-semibold text-foreground">{fmt(row.amount_due)}</span>
    ),
  },
  {
    key: 'amount_paid',
    label: 'Amount Paid',
    sortable: true,
    render: row => (
      <span
        className={`font-tabular font-semibold ${row.amount_paid >= row.amount_due ? 'text-success' : row.amount_paid > 0 ? 'text-warning' : 'text-muted-foreground'}`}
      >
        {row.amount_paid > 0 ? fmt(row.amount_paid) : '—'}
      </span>
    ),
  },
  {
    key: 'penalty_applied',
    label: 'Penalty',
    sortable: true,
    render: row => (
      <span
        className={`font-tabular text-sm ${row.penalty_applied > 0 ? 'text-danger font-semibold' : 'text-muted-foreground'}`}
      >
        {row.penalty_applied > 0 ? fmt(row.penalty_applied) : '—'}
      </span>
    ),
  },
  {
    key: 'carry_forward',
    label: 'Carry Forward',
    sortable: true,
    render: row => (
      <span
        className={`font-tabular text-sm ${row.carry_forward > 0 ? 'text-danger font-bold' : 'text-muted-foreground'}`}
      >
        {row.carry_forward > 0 ? fmt(row.carry_forward) : '—'}
      </span>
    ),
  },
  {
    key: 'status',
    label: 'Status',
    sortable: true,
    render: row => (
      <Badge variant={STATUS_VARIANT[row.status] ?? 'secondary'} className="capitalize">
        {row.status}
      </Badge>
    ),
  },
];

// ─── Typed DataTable wrapper to avoid generic JSX parsing issues ──────────────
const ContributionsDataTable = DataTable as React.ComponentType<
  Parameters<typeof DataTable<ContributionResponse>>[0]
>;

// ─── KPI card animation ───────────────────────────────────────────────────────

const cardVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.08, duration: 0.3, ease: 'easeOut' as const },
  }),
};

// ─── Contributions Page ───────────────────────────────────────────────────────

export default function ContributionsPage() {
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [showRecordModal, setShowRecordModal] = useState(false);
  const queryClient = useQueryClient();

  const {
    data: rawContributions = [],
    isLoading,
    error,
  } = useQuery<ContributionResponse[]>({
    queryKey: ['contributions'],
    queryFn: () => contributionsApi.list({ skip: 0, limit: 500 }),
    staleTime: 30_000,
  });

  // Apply status filter
  const contributions =
    statusFilter === 'all'
      ? rawContributions
      : rawContributions.filter(c => c.status === statusFilter);

  // KPI aggregates
  const totalDue = rawContributions.reduce((s, c) => s + c.amount_due, 0);
  const totalPaid = rawContributions.reduce((s, c) => s + c.amount_paid, 0);
  const totalOverdue = rawContributions
    .filter(c => c.status === 'overdue')
    .reduce((s, c) => s + (c.amount_due - c.amount_paid), 0);
  const totalPenalties = rawContributions.reduce((s, c) => s + c.penalty_applied, 0);

  const kpiCards = [
    {
      id: 'kpi-due',
      label: 'Total Due',
      value: fmt(totalDue),
      icon: Receipt,
      color: 'var(--primary)',
    },
    {
      id: 'kpi-paid',
      label: 'Total Collected',
      value: fmt(totalPaid),
      icon: CheckCircle2,
      color: 'var(--success)',
    },
    {
      id: 'kpi-overdue',
      label: 'Outstanding',
      value: fmt(totalOverdue),
      icon: AlertCircle,
      color: 'var(--danger)',
    },
    {
      id: 'kpi-penalties',
      label: 'Penalties Applied',
      value: fmt(totalPenalties),
      icon: Clock,
      color: 'var(--warning)',
    },
  ];

  const statusFilters = [
    { key: 'all', label: 'All' },
    { key: 'paid', label: 'Paid' },
    { key: 'pending', label: 'Pending' },
    { key: 'overdue', label: 'Overdue' },
    { key: 'partial', label: 'Partial' },
  ];

  return (
    <PageTransition>
      <div className="space-y-6">
        {/* ── Page header ── */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Contributions</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Track levy contributions, payments, penalties, and carry-forward balances
            </p>
          </div>
          <Button size="sm" onClick={() => setShowRecordModal(true)}>
            <Plus size={15} className="mr-1.5" />
            Record Contribution
          </Button>
        </div>

        {/* ── KPI cards ── */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {kpiCards.map((card, i) => {
            const Icon = card.icon;
            return (
              <motion.div
                key={card.id}
                custom={i}
                variants={cardVariants}
                initial="hidden"
                animate="visible"
                whileHover={{ y: -2 }}
              >
                <Card style={{ borderLeft: `4px solid ${card.color}` }}>
                  <CardContent className="p-4 flex items-center gap-3">
                    <div className="w-9 h-9 rounded-lg bg-muted flex items-center justify-center flex-shrink-0">
                      <Icon size={16} className="text-foreground" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs text-muted-foreground font-medium truncate">
                        {card.label}
                      </p>
                      <p className="text-base font-bold font-tabular text-foreground truncate">
                        {card.value}
                      </p>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>

        {/* ── DataTable ── */}
        <Card>
          <CardContent className="p-4">
            <ContributionsDataTable
              columns={COLUMNS}
              data={contributions}
              rowKey="id"
              isLoading={isLoading}
              error={error ? 'Failed to load contributions. Showing cached data.' : null}
              searchPlaceholder="Search by member ID, reference, status…"
              searchFields={['member_id', 'reference_number', 'status']}
              dateField="due_date"
              exportFilename="silverbirch-contributions"
              emptyMessage="No contributions found"
              emptyDescription="No contributions match your current filters or date range."
              toolbar={
                <div className="flex items-center gap-2 flex-wrap">
                  {statusFilters.map(f => (
                    <button
                      key={f.key}
                      onClick={() => setStatusFilter(f.key)}
                      className={[
                        'px-3 py-1.5 text-xs font-semibold rounded-lg transition-all duration-150',
                        statusFilter === f.key
                          ? 'bg-primary text-white'
                          : 'bg-muted text-muted-foreground hover:bg-border',
                      ].join(' ')}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>
              }
              bulkActions={ids => (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => toast.success(`Exported ${ids.size} contribution records`)}
                >
                  Export Selected
                </Button>
              )}
            />
          </CardContent>
        </Card>
      </div>

      {showRecordModal && (
        <RecordContributionModal
          onClose={() => setShowRecordModal(false)}
          onCreated={() => queryClient.invalidateQueries({ queryKey: ['contributions'] })}
        />
      )}
    </PageTransition>
  );
}
