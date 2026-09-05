import React from 'react';
import type {
  UnitStatus,
  LeaseStatus,
  PaymentStatus,
  WorkOrderStatus,
  WorkOrderPriority,
} from '@/types';

type BadgeVariant = 'success' | 'warning' | 'danger' | 'info' | 'muted' | 'accent';

interface BadgeConfig {
  label: string;
  variant: BadgeVariant;
}

const UNIT_STATUS_MAP: Record<UnitStatus, BadgeConfig> = {
  occupied: { label: 'Occupied', variant: 'success' },
  vacant: { label: 'Vacant', variant: 'muted' },
  notice_given: { label: 'Notice Given', variant: 'warning' },
  maintenance: { label: 'Maintenance', variant: 'info' },
};

const LEASE_STATUS_MAP: Record<LeaseStatus, BadgeConfig> = {
  active: { label: 'Active', variant: 'success' },
  expiring: { label: 'Expiring', variant: 'warning' },
  expired: { label: 'Expired', variant: 'danger' },
  terminated: { label: 'Terminated', variant: 'danger' },
  draft: { label: 'Draft', variant: 'muted' },
};

const PAYMENT_STATUS_MAP: Record<PaymentStatus, BadgeConfig> = {
  paid: { label: 'Paid', variant: 'success' },
  pending: { label: 'Pending', variant: 'info' },
  overdue: { label: 'Overdue', variant: 'danger' },
  partial: { label: 'Partial', variant: 'warning' },
  written_off: { label: 'Written Off', variant: 'muted' },
  completed: { label: 'Completed', variant: 'success' },
  failed: { label: 'Failed', variant: 'danger' },
  reversed: { label: 'Reversed', variant: 'warning' },
};

const WO_STATUS_MAP: Record<WorkOrderStatus, BadgeConfig> = {
  new: { label: 'New', variant: 'info' },
  assigned: { label: 'Assigned', variant: 'accent' },
  in_progress: { label: 'In Progress', variant: 'warning' },
  pending_approval: { label: 'Pending Approval', variant: 'accent' },
  closed: { label: 'Closed', variant: 'success' },
  cancelled: { label: 'Cancelled', variant: 'muted' },
};

const WO_PRIORITY_MAP: Record<WorkOrderPriority, BadgeConfig> = {
  critical: { label: 'Critical', variant: 'danger' },
  high: { label: 'High', variant: 'warning' },
  medium: { label: 'Medium', variant: 'info' },
  low: { label: 'Low', variant: 'muted' },
};

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  success: 'bg-green-50 text-green-700 border border-green-200',
  warning: 'bg-amber-50 text-amber-700 border border-amber-200',
  danger: 'bg-red-50 text-red-700 border border-red-200',
  info: 'bg-blue-50 text-blue-700 border border-blue-200',
  muted: 'bg-muted text-muted-foreground border border-border',
  accent: 'bg-orange-50 text-orange-700 border border-orange-200',
};

interface Props {
  type: 'unit' | 'lease' | 'payment' | 'workorder' | 'priority';
  value: string;
  className?: string;
}

export default function StatusBadge({ type, value, className = '' }: Props) {
  let config: BadgeConfig = { label: value, variant: 'muted' };

  if (type === 'unit') config = UNIT_STATUS_MAP[value as UnitStatus] ?? config;
  else if (type === 'lease') config = LEASE_STATUS_MAP[value as LeaseStatus] ?? config;
  else if (type === 'payment') config = PAYMENT_STATUS_MAP[value as PaymentStatus] ?? config;
  else if (type === 'workorder') config = WO_STATUS_MAP[value as WorkOrderStatus] ?? config;
  else if (type === 'priority') config = WO_PRIORITY_MAP[value as WorkOrderPriority] ?? config;

  return (
    <span className={`status-badge ${VARIANT_CLASSES[config.variant]} ${className}`}>
      {config.label}
    </span>
  );
}
