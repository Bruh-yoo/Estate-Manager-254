'use client';
/**
 * SilverBirch Estate Manager — Tenant Dashboard
 * Read-only view for tenants: unit info, lease terms, payment obligations,
 * maintenance requests, and estate notices.
 */
import React, { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import StatusBadge from '@/components/ui/StatusBadge';
import {
  Home,
  CreditCard,
  Wrench,
  Bell,
  FileText,
  Calendar,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Building2,
  Bed,
  Bath,
  Car,
  Maximize2,
  Phone,
  Mail,
  User,
  Info,
  TrendingUp,
  Shield,
  Lock,
} from 'lucide-react';
import { contributionsApi } from '@/lib/api/contributions';
import { maintenanceApi } from '@/lib/api/maintenance';
import { communicationsApi } from '@/lib/api/communications';
import { useAuthStore } from '@/store/authStore';
import type { Transaction } from '@/types';

type Tab = 'overview' | 'payments' | 'maintenance' | 'notices';

const TABS: { id: Tab; label: string; icon: React.ElementType }[] = [
  { id: 'overview', label: 'My Unit', icon: Home },
  { id: 'payments', label: 'Payments', icon: CreditCard },
  { id: 'maintenance', label: 'Maintenance', icon: Wrench },
  { id: 'notices', label: 'Notices', icon: Bell },
];

function LeaseProgressBar({ start, end }: { start: string; end: string }) {
  const startMs = new Date(start).getTime();
  const endMs = new Date(end).getTime();
  const nowMs = Date.now();
  const pct = Math.min(100, Math.max(0, ((nowMs - startMs) / (endMs - startMs)) * 100));
  const daysLeft = Math.max(0, Math.ceil((endMs - nowMs) / 86400000));
  return (
    <div className="space-y-1.5">
      <div className="flex justify-between text-xs text-muted-foreground">
        <span>{start}</span>
        <span className="font-medium text-foreground">{daysLeft} days remaining</span>
        <span>{end}</span>
      </div>
      <div className="h-2 rounded-full bg-muted overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${pct}%`, background: 'var(--gradient-primary)' }}
        />
      </div>
    </div>
  );
}

function ReadOnlyBadge() {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
      <Lock size={10} /> Read-only
    </span>
  );
}

export default function TenantDashboardPage() {
  const [activeTab, setActiveTab] = useState<Tab>('overview');
  const { user } = useAuthStore();

  const { data: contributions = [] } = useQuery({
    queryKey: ['tenant-contributions', user?.id],
    queryFn: () => contributionsApi.list(0, 100),
    enabled: Boolean(user?.id),
  });

  const { data: workOrders = [] } = useQuery({
    queryKey: ['tenant-work-orders'],
    queryFn: () => maintenanceApi.listWorkOrders(),
  });

  const { data: noticeMessages = { items: [] } } = useQuery({
    queryKey: ['tenant-notices', user?.id],
    queryFn: () => communicationsApi.listMessages({ channel: 'in_app', limit: 20 }),
    enabled: Boolean(user?.id),
  });

  const memberContributions = useMemo(
    () => contributions.filter(c => c.member_id === user?.id),
    [contributions, user?.id]
  );

  const tenantTxns: Transaction[] = useMemo(
    () =>
      memberContributions.map(c => ({
        id: `cont-${c.id}`,
        date: c.due_date,
        unitId: String(c.plot_id),
        unitNumber: `Plot ${c.plot_id}`,
        tenantName: user?.first_name ?? 'Tenant',
        type: c.status === 'overdue' ? 'penalty' : 'levy',
        description: c.reference_number ?? `Contribution #${c.id}`,
        amount: c.amount_due,
        balance: Math.max(0, c.amount_due - c.amount_paid),
        status: c.status,
        reference: c.reference_number ?? `CONT-${c.id}`,
      })),
    [memberContributions, user?.first_name]
  );

  const tenantWorkOrders = useMemo(
    () => workOrders.filter(wo => memberContributions.some(c => String(c.plot_id) === wo.unitId)),
    [workOrders, memberContributions]
  );

  const notices = noticeMessages.items.map(m => ({
    id: String(m.id),
    title: m.subject ?? 'Estate Notice',
    body: m.content,
    publishedDate: new Date(m.created_at).toLocaleDateString('en-KE'),
    publishedBy: 'Estate Office',
    priority: 'normal' as 'normal' | 'urgent',
    category: 'General' as const,
    expiryDate: undefined,
  }));

  const arrearsBalance = memberContributions.reduce(
    (sum, c) => sum + Math.max(0, c.amount_due - c.amount_paid),
    0
  );
  const primaryContribution = memberContributions[0];
  const lastPaid = memberContributions.find(c => c.amount_paid > 0);

  const unit = {
    unitNumber: primaryContribution ? `Plot ${primaryContribution.plot_id}` : '—',
    block: '—',
    type: 'residential' as const,
    sizeSqm: 0,
    bedrooms: 0,
    bathrooms: 0,
    parkingBays: 0,
    status: 'occupied' as const,
    monthlyLevy: primaryContribution?.amount_due ?? 0,
    arrearsBalance,
    tenantName: user ? `${user.first_name} ${user.last_name}`.trim() : 'Tenant',
    tenantEmail: user?.email ?? '—',
    tenantPhone: '—',
    leaseStatus: 'active' as const,
    leaseStart: '',
    leaseEnd: '',
    lastPaymentAmount: lastPaid?.amount_paid,
    lastPaymentDate: lastPaid?.due_date,
  };

  const isOverdue = unit.arrearsBalance > 0;

  return (
    <AppLayout activeRoute="/tenant-dashboard">
      <PageTransition>
        <div className="space-y-6 fade-in">
          {/* ── Header ──────────────────────────────────────────────────── */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <h1 className="text-2xl font-bold text-foreground">Tenant Dashboard</h1>
                <ReadOnlyBadge />
              </div>
              <p className="text-sm text-muted-foreground">
                Welcome, {user?.first_name ?? unit.tenantName?.split(' ')[0]} · Unit{' '}
                {unit.unitNumber} · {unit.block}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-muted text-xs text-muted-foreground">
                <Shield size={13} />
                <span>Tenant View — Property data is read-only</span>
              </div>
            </div>
          </div>

          {/* ── KPI Strip ───────────────────────────────────────────────── */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              {
                label: 'Monthly Levy',
                value: `KES ${unit.monthlyLevy.toLocaleString()}`,
                icon: CreditCard,
                color: 'text-primary',
                bg: 'bg-primary/10',
              },
              {
                label: 'Outstanding Balance',
                value: isOverdue ? `KES ${unit.arrearsBalance.toLocaleString()}` : 'Up to date',
                icon: isOverdue ? AlertTriangle : CheckCircle2,
                color: isOverdue ? 'text-red-400' : 'text-green-400',
                bg: isOverdue ? 'bg-red-500/10' : 'bg-green-500/10',
              },
              {
                label: 'Lease Status',
                value: unit.leaseStatus
                  ? unit.leaseStatus.charAt(0).toUpperCase() + unit.leaseStatus.slice(1)
                  : '—',
                icon: FileText,
                color:
                  unit.leaseStatus === 'active'
                    ? 'text-green-400'
                    : unit.leaseStatus === 'expiring'
                      ? 'text-amber-400'
                      : 'text-red-400',
                bg:
                  unit.leaseStatus === 'active'
                    ? 'bg-green-500/10'
                    : unit.leaseStatus === 'expiring'
                      ? 'bg-amber-500/10'
                      : 'bg-red-500/10',
              },
              {
                label: 'Open Work Orders',
                value: `${tenantWorkOrders.filter(w => w.status !== 'closed' && w.status !== 'cancelled').length} active`,
                icon: Wrench,
                color: 'text-blue-400',
                bg: 'bg-blue-500/10',
              },
            ].map(kpi => (
              <div key={kpi.label} className="card-base p-4 flex items-center gap-3">
                <div
                  className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${kpi.bg}`}
                >
                  <kpi.icon size={18} className={kpi.color} />
                </div>
                <div className="min-w-0">
                  <p className="text-xs text-muted-foreground truncate">{kpi.label}</p>
                  <p className={`text-sm font-bold truncate ${kpi.color}`}>{kpi.value}</p>
                </div>
              </div>
            ))}
          </div>

          {/* ── Tabs ────────────────────────────────────────────────────── */}
          <div className="flex gap-1 p-1 rounded-xl bg-muted w-full sm:w-auto overflow-x-auto">
            {TABS.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-all whitespace-nowrap ${
                  activeTab === tab.id
                    ? 'bg-card text-foreground shadow-sm'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
              >
                <tab.icon size={14} />
                {tab.label}
              </button>
            ))}
          </div>

          {/* ── Tab: Overview ───────────────────────────────────────────── */}
          {activeTab === 'overview' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Unit Details */}
              <div className="lg:col-span-2 space-y-4">
                <div className="card-base p-6">
                  <div className="flex items-start justify-between mb-5">
                    <div className="flex items-center gap-4">
                      <div className="w-14 h-14 rounded-2xl gradient-primary flex items-center justify-center">
                        <Home size={26} className="text-white" />
                      </div>
                      <div>
                        <h2 className="text-xl font-bold text-foreground">
                          Unit {unit.unitNumber}
                        </h2>
                        <p className="text-sm text-muted-foreground capitalize">
                          {unit.type} · {unit.block} · Silverwood Estate
                        </p>
                      </div>
                    </div>
                    <StatusBadge type="unit" value={unit.status} />
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5">
                    {[
                      { icon: Maximize2, label: 'Size', value: `${unit.sizeSqm} m²` },
                      { icon: Bed, label: 'Bedrooms', value: `${unit.bedrooms} bed` },
                      { icon: Bath, label: 'Bathrooms', value: `${unit.bathrooms} bath` },
                      {
                        icon: Car,
                        label: 'Parking',
                        value: `${unit.parkingBays} bay${unit.parkingBays > 1 ? 's' : ''}`,
                      },
                    ].map(d => (
                      <div
                        key={d.label}
                        className="bg-muted rounded-xl p-3 flex items-center gap-2"
                      >
                        <d.icon size={14} className="text-muted-foreground flex-shrink-0" />
                        <div>
                          <p className="text-xs text-muted-foreground">{d.label}</p>
                          <p className="text-sm font-semibold text-foreground">{d.value}</p>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Lease progress */}
                  {unit.leaseStart && unit.leaseEnd && (
                    <div className="border border-border rounded-xl p-4">
                      <div className="flex items-center justify-between mb-3">
                        <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                          <Calendar size={14} className="text-primary" /> Lease Term
                        </h3>
                        <StatusBadge type="lease" value={unit.leaseStatus ?? 'active'} />
                      </div>
                      <LeaseProgressBar start={unit.leaseStart} end={unit.leaseEnd} />
                    </div>
                  )}
                </div>

                {/* Read-only property info notice */}
                <div className="card-base p-4 border border-amber-500/20 bg-amber-500/5">
                  <div className="flex items-start gap-3">
                    <Info size={16} className="text-amber-400 flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-amber-300">
                        Read-Only Property Access
                      </p>
                      <p className="text-xs text-muted-foreground mt-0.5">
                        As a tenant, you can view property details and your lease information. To
                        request changes or raise concerns, please contact the estate manager.
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Contact & Lease sidebar */}
              <div className="space-y-4">
                <div className="card-base p-5">
                  <h3 className="text-sm font-semibold text-foreground mb-4 flex items-center gap-2">
                    <User size={14} className="text-primary" /> Tenant Information
                  </h3>
                  <div className="space-y-3">
                    {[
                      { icon: User, label: 'Name', value: unit.tenantName ?? '—' },
                      { icon: Mail, label: 'Email', value: unit.tenantEmail ?? '—' },
                      { icon: Phone, label: 'Phone', value: unit.tenantPhone ?? '—' },
                    ].map(row => (
                      <div key={row.label} className="flex items-center gap-3">
                        <div className="w-7 h-7 rounded-lg bg-muted flex items-center justify-center flex-shrink-0">
                          <row.icon size={12} className="text-muted-foreground" />
                        </div>
                        <div className="min-w-0">
                          <p className="text-xs text-muted-foreground">{row.label}</p>
                          <p className="text-sm font-medium text-foreground truncate">
                            {row.value}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="card-base p-5">
                  <h3 className="text-sm font-semibold text-foreground mb-4 flex items-center gap-2">
                    <Building2 size={14} className="text-primary" /> Property Details
                  </h3>
                  <div className="space-y-2 text-sm">
                    {[
                      { label: 'Plot / Unit', value: unit.unitNumber },
                      { label: 'Block', value: unit.block },
                      { label: 'Category', value: 'Residential' },
                      {
                        label: 'Type',
                        value: unit.type.charAt(0).toUpperCase() + unit.type.slice(1),
                      },
                      { label: 'Monthly Levy', value: `KES ${unit.monthlyLevy.toLocaleString()}` },
                    ].map(row => (
                      <div
                        key={row.label}
                        className="flex justify-between py-1.5 border-b border-border/50 last:border-0"
                      >
                        <span className="text-muted-foreground">{row.label}</span>
                        <span className="font-medium text-foreground">{row.value}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ── Tab: Payments ───────────────────────────────────────────── */}
          {activeTab === 'payments' && (
            <div className="space-y-4">
              {/* Outstanding alert */}
              {isOverdue && (
                <div className="card-base p-4 border border-red-500/30 bg-red-500/5 flex items-center gap-3">
                  <AlertTriangle size={18} className="text-red-400 flex-shrink-0" />
                  <div>
                    <p className="text-sm font-semibold text-red-300">
                      Outstanding Balance: KES {unit.arrearsBalance.toLocaleString()}
                    </p>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      Please settle your arrears to avoid late payment penalties. Contact the
                      finance office for payment arrangements.
                    </p>
                  </div>
                </div>
              )}

              {/* Payment summary */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {[
                  {
                    label: 'Monthly Levy',
                    value: `KES ${unit.monthlyLevy.toLocaleString()}`,
                    sub: 'Due 1st of each month',
                    color: 'text-foreground',
                  },
                  {
                    label: 'Outstanding',
                    value: isOverdue ? `KES ${unit.arrearsBalance.toLocaleString()}` : 'KES 0',
                    sub: isOverdue ? 'Overdue — action required' : 'Account in good standing',
                    color: isOverdue ? 'text-red-400' : 'text-green-400',
                  },
                  {
                    label: 'Last Payment',
                    value: unit.lastPaymentAmount
                      ? `KES ${unit.lastPaymentAmount.toLocaleString()}`
                      : '—',
                    sub: unit.lastPaymentDate ?? '—',
                    color: 'text-foreground',
                  },
                ].map(s => (
                  <div key={s.label} className="card-base p-5">
                    <p className="text-xs text-muted-foreground mb-1">{s.label}</p>
                    <p className={`text-xl font-bold ${s.color}`}>{s.value}</p>
                    <p className="text-xs text-muted-foreground mt-1">{s.sub}</p>
                  </div>
                ))}
              </div>

              {/* Transaction history */}
              <div className="card-base overflow-hidden">
                <div className="px-5 py-4 border-b border-border flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                    <TrendingUp size={14} className="text-primary" /> Payment History
                  </h3>
                  <ReadOnlyBadge />
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border bg-muted/30">
                        {['Date', 'Description', 'Amount', 'Balance', 'Status', 'Reference'].map(
                          h => (
                            <th
                              key={h}
                              className="px-4 py-3 text-left text-xs font-semibold text-muted-foreground"
                            >
                              {h}
                            </th>
                          )
                        )}
                      </tr>
                    </thead>
                    <tbody>
                      {tenantTxns.length === 0 ? (
                        <tr>
                          <td
                            colSpan={6}
                            className="px-4 py-8 text-center text-muted-foreground text-sm"
                          >
                            No transactions found
                          </td>
                        </tr>
                      ) : (
                        tenantTxns.map(txn => (
                          <tr
                            key={txn.id}
                            className="border-b border-border/50 hover:bg-muted/20 transition-colors"
                          >
                            <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                              {txn.date}
                            </td>
                            <td className="px-4 py-3 text-foreground max-w-[200px] truncate">
                              {txn.description}
                            </td>
                            <td
                              className={`px-4 py-3 font-semibold font-tabular whitespace-nowrap ${txn.type === 'payment' ? 'text-green-400' : txn.type === 'penalty' ? 'text-red-400' : 'text-foreground'}`}
                            >
                              {txn.type === 'payment' ? '+' : ''}KES{' '}
                              {Math.abs(txn.amount).toLocaleString()}
                            </td>
                            <td className="px-4 py-3 font-tabular text-muted-foreground">
                              KES {txn.balance.toLocaleString()}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                                  txn.status === 'paid'
                                    ? 'bg-green-500/10 text-green-400'
                                    : txn.status === 'overdue'
                                      ? 'bg-red-500/10 text-red-400'
                                      : 'bg-amber-500/10 text-amber-400'
                                }`}
                              >
                                {txn.status}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-xs text-muted-foreground font-mono">
                              {txn.reference}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* ── Tab: Maintenance ────────────────────────────────────────── */}
          {activeTab === 'maintenance' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <p className="text-sm text-muted-foreground">
                  {tenantWorkOrders.length} work order{tenantWorkOrders.length !== 1 ? 's' : ''} for
                  your unit
                </p>
                <ReadOnlyBadge />
              </div>

              {tenantWorkOrders.length === 0 ? (
                <div className="card-base p-12 text-center">
                  <Wrench size={32} className="text-muted-foreground mx-auto mb-3" />
                  <p className="text-sm text-muted-foreground">
                    No maintenance requests for your unit
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {tenantWorkOrders.map(wo => (
                    <div key={wo.id} className="card-base p-5">
                      <div className="flex items-start justify-between gap-4 mb-3">
                        <div className="flex items-center gap-3">
                          <div
                            className={`w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0 ${
                              wo.priority === 'critical'
                                ? 'bg-red-500/10'
                                : wo.priority === 'high'
                                  ? 'bg-orange-500/10'
                                  : wo.priority === 'medium'
                                    ? 'bg-amber-500/10'
                                    : 'bg-blue-500/10'
                            }`}
                          >
                            <Wrench
                              size={15}
                              className={
                                wo.priority === 'critical'
                                  ? 'text-red-400'
                                  : wo.priority === 'high'
                                    ? 'text-orange-400'
                                    : wo.priority === 'medium'
                                      ? 'text-amber-400'
                                      : 'text-blue-400'
                              }
                            />
                          </div>
                          <div>
                            <p className="text-sm font-semibold text-foreground">{wo.woNumber}</p>
                            <p className="text-xs text-muted-foreground">{wo.category}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-2 flex-shrink-0">
                          <span
                            className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${
                              wo.priority === 'critical'
                                ? 'bg-red-500/10 text-red-400'
                                : wo.priority === 'high'
                                  ? 'bg-orange-500/10 text-orange-400'
                                  : wo.priority === 'medium'
                                    ? 'bg-amber-500/10 text-amber-400'
                                    : 'bg-blue-500/10 text-blue-400'
                            }`}
                          >
                            {wo.priority}
                          </span>
                          <StatusBadge type="workorder" value={wo.status} />
                        </div>
                      </div>
                      <p className="text-sm text-foreground mb-3">{wo.description}</p>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                        {[
                          { label: 'Logged', value: wo.createdDate },
                          { label: 'Target', value: wo.targetDate },
                          { label: 'Assigned To', value: wo.assignedTo ?? 'Unassigned' },
                          {
                            label: 'Est. Cost',
                            value: wo.estimatedCost
                              ? `KES ${wo.estimatedCost.toLocaleString()}`
                              : '—',
                          },
                        ].map(d => (
                          <div key={d.label} className="bg-muted rounded-lg p-2">
                            <p className="text-muted-foreground">{d.label}</p>
                            <p className="font-medium text-foreground mt-0.5">{d.value}</p>
                          </div>
                        ))}
                      </div>
                      {wo.notes && (
                        <p className="mt-3 text-xs text-muted-foreground bg-muted rounded-lg px-3 py-2 italic">
                          Note: {wo.notes}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* Info: to raise a new request */}
              <div className="card-base p-4 border border-primary/20 bg-primary/5">
                <div className="flex items-start gap-3">
                  <Info size={15} className="text-primary flex-shrink-0 mt-0.5" />
                  <p className="text-xs text-muted-foreground">
                    To raise a new maintenance request, please contact the estate manager or use the
                    Resident Portal. Tenants cannot create work orders directly.
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* ── Tab: Notices ────────────────────────────────────────────── */}
          {activeTab === 'notices' && (
            <div className="space-y-3">
              {notices.length === 0 ? (
                <div className="card-base p-12 text-center">
                  <Bell size={32} className="text-muted-foreground mx-auto mb-3" />
                  <p className="text-sm text-muted-foreground">No notices at this time</p>
                </div>
              ) : (
                notices.map(notice => (
                  <div
                    key={notice.id}
                    className={`card-base p-5 border-l-4 ${
                      notice.priority === 'urgent'
                        ? 'border-l-red-500'
                        : notice.priority === 'normal'
                          ? 'border-l-primary'
                          : 'border-l-blue-500'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-4 mb-2">
                      <div className="flex items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                            notice.priority === 'urgent'
                              ? 'bg-red-500/10 text-red-400'
                              : notice.priority === 'normal'
                                ? 'bg-primary/10 text-primary'
                                : 'bg-blue-500/10 text-blue-400'
                          }`}
                        >
                          {notice.priority}
                        </span>
                        <span className="text-xs text-muted-foreground bg-muted px-2 py-0.5 rounded-full">
                          {notice.category}
                        </span>
                      </div>
                      <div className="flex items-center gap-1 text-xs text-muted-foreground whitespace-nowrap">
                        <Clock size={11} />
                        {notice.publishedDate}
                      </div>
                    </div>
                    <h3 className="text-sm font-semibold text-foreground mb-1">{notice.title}</h3>
                    <p className="text-sm text-muted-foreground leading-relaxed">{notice.body}</p>
                    <div className="flex items-center justify-between mt-3 pt-3 border-t border-border/50">
                      <span className="text-xs text-muted-foreground">
                        Published by {notice.publishedBy}
                      </span>
                      {notice.expiryDate && (
                        <span className="text-xs text-muted-foreground flex items-center gap-1">
                          <Calendar size={11} /> Expires {notice.expiryDate}
                        </span>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </PageTransition>
    </AppLayout>
  );
}
