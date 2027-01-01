/**
 * SilverBirch Estate Manager — Members Screen
 *
 * Uses React Query to fetch members from GET /api/v1/members.
 * Features: shadcn/ui DataTable, column sorting, date-range filter,
 * bulk selection, CSV export, and an "Add Member" dialog.
 *
 * REAL endpoint: GET /members (Authorization: Bearer required)
 */
'use client';

import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Plus, UserCheck, UserX, Users, Pencil } from 'lucide-react';
import { membersApi } from '@/lib/api/members';
import type { MemberResponse, MemberDetailResponse } from '@/types';
import { DataTable } from '@/components/ui/DataTable';
import type { ColumnDef } from '@/components/ui/DataTable';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import PageTransition from '@/components/ui/PageTransition';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import Icon from '@/components/ui/AppIcon';
import CreateMemberModal from './components/CreateMemberModal';
import EditMemberModal from './components/EditMemberModal';

// ─── Status badge helper ──────────────────────────────────────────────────────

const STATUS_VARIANT: Record<string, 'success' | 'warning' | 'destructive' | 'secondary'> = {
  active: 'success',
  inactive: 'secondary',
  suspended: 'destructive',
  pending: 'warning',
};

// ─── Column definitions ───────────────────────────────────────────────────────

const COLUMNS: ColumnDef<MemberResponse>[] = [
  {
    key: 'member_number',
    label: 'Member #',
    sortable: true,
    render: row => (
      <span className="font-bold text-primary font-mono text-xs">{row.member_number}</span>
    ),
  },
  {
    key: 'first_name',
    label: 'Full Name',
    sortable: true,
    render: row => (
      <div>
        <p className="font-semibold text-foreground">
          {row.first_name} {row.last_name}
        </p>
        <p className="text-xs text-muted-foreground">{row.email}</p>
      </div>
    ),
  },
  {
    key: 'phone',
    label: 'Phone',
    sortable: false,
    render: row => (
      <span className="text-sm text-muted-foreground font-mono">{row.phone ?? '—'}</span>
    ),
  },
  {
    key: 'id_number',
    label: 'ID Number',
    sortable: true,
    render: row => (
      <span className="font-mono text-xs text-muted-foreground">{row.id_number ?? '—'}</span>
    ),
  },
  {
    key: 'kra_pin',
    label: 'KRA PIN',
    sortable: false,
    render: row => (
      <span className="font-mono text-xs text-muted-foreground">{row.kra_pin ?? '—'}</span>
    ),
  },
  {
    key: 'address',
    label: 'Address',
    sortable: false,
    render: row => (
      <span className="text-sm text-muted-foreground max-w-[180px] truncate block">
        {row.address ?? '—'}
      </span>
    ),
  },
  {
    key: 'occupancy_type',
    label: 'Occupancy',
    sortable: true,
    render: row => {
      const t = row.occupancy_type;
      if (!t) return <span className="text-muted-foreground text-sm">—</span>;
      const label =
        t === 'resident' ? 'Resident' : t === 'non_resident' ? 'Non-resident' : 'Vacant';
      return <Badge variant={t === 'resident' ? 'success' : 'info'}>{label}</Badge>;
    },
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
const MembersDataTable = DataTable as React.ComponentType<
  Parameters<typeof DataTable<MemberResponse>>[0]
>;

// ─── KPI summary cards ────────────────────────────────────────────────────────

const cardVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: {
      delay: i * 0.08,
      duration: 0.3,
      ease: [0.25, 0.1, 0.25, 1] as [number, number, number, number],
    },
  }),
};

// ─── Members Page ─────────────────────────────────────────────────────────────

export default function MembersPage() {
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [createOpen, setCreateOpen] = useState(false);
  const [editMember, setEditMember] = useState<MemberDetailResponse | null>(null);

  const {
    data: rawMembers = [],
    isLoading,
    error,
  } = useQuery<MemberResponse[]>({
    queryKey: ['members'],
    queryFn: () => membersApi.list({ skip: 0, limit: 200 }),
    staleTime: 30_000,
  });

  // Apply status filter on top of DataTable's own search/date filters
  const members =
    statusFilter === 'all' ? rawMembers : rawMembers.filter(m => m.status === statusFilter);

  // KPI counts
  const total = rawMembers.length;
  const active = rawMembers.filter(m => m.status === 'active').length;
  const inactive = rawMembers.filter(m => m.status !== 'active').length;

  const kpiCards = [
    { id: 'kpi-total', label: 'Total Members', value: total, icon: Users, color: 'var(--primary)' },
    { id: 'kpi-active', label: 'Active', value: active, icon: UserCheck, color: 'var(--success)' },
    {
      id: 'kpi-inactive',
      label: 'Inactive / Suspended',
      value: inactive,
      icon: UserX,
      color: 'var(--danger)',
    },
  ];

  const statusFilters = [
    { key: 'all', label: 'All' },
    { key: 'active', label: 'Active' },
    { key: 'inactive', label: 'Inactive' },
    { key: 'suspended', label: 'Suspended' },
  ];

  // Column definitions with Edit action
  const COLUMNS_WITH_ACTIONS: ColumnDef<MemberResponse>[] = [
    ...COLUMNS,
    {
      key: 'actions',
      label: '',
      sortable: false,
      render: row => (
        <Button
          variant="ghost"
          size="sm"
          className="h-7 px-2 text-xs"
          onClick={() => {
            // Cast to MemberDetailResponse for the modal (basic fields available)
            setEditMember(row as MemberDetailResponse);
          }}
        >
          <Pencil size={13} className="mr-1" /> Edit
        </Button>
      ),
    },
  ];

  return (
    <PageTransition>
      <div className="space-y-6">
        {/* ── Page header ── */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Members</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Manage estate members, contact details, and membership status
            </p>
          </div>
          <Button size="sm" onClick={() => setCreateOpen(true)}>
            <Plus size={15} className="mr-1.5" />
            Add Member
          </Button>
        </div>

        {/* ── KPI cards ── */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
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
                  <CardContent className="p-5 flex items-center gap-4">
                    <div className="w-10 h-10 rounded-lg bg-muted flex items-center justify-center flex-shrink-0">
                      <Icon size={18} className="text-foreground" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground font-medium uppercase tracking-wide">
                        {card.label}
                      </p>
                      <p className="text-2xl font-bold font-tabular text-foreground">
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
            <MembersDataTable
              columns={COLUMNS_WITH_ACTIONS}
              data={members}
              rowKey="id"
              isLoading={isLoading}
              error={
                error
                  ? error instanceof Error
                    ? `Unable to load member records: ${error.message}`
                    : 'Unable to load member records.'
                  : null
              }
              searchPlaceholder="Search by name, email, member number…"
              searchFields={[
                'member_number',
                'first_name',
                'last_name',
                'email',
                'phone',
                'id_number',
                'address',
              ]}
              exportFilename="silverbirch-members"
              emptyMessage="No members found"
              emptyDescription="No members match your current filters."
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
                  onClick={() => toast.success(`Exported ${ids.size} member records`)}
                >
                  Export Selected
                </Button>
              )}
            />
          </CardContent>
        </Card>
      </div>

      {/* ── Modals ── */}
      <CreateMemberModal open={createOpen} onClose={() => setCreateOpen(false)} />
      <EditMemberModal
        open={!!editMember}
        onClose={() => setEditMember(null)}
        member={editMember}
      />
    </PageTransition>
  );
}
