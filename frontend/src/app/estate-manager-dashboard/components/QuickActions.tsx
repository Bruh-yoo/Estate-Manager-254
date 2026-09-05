import React from 'react';
import Link from 'next/link';
import { Plus, DollarSign, Wrench, Bell, FileText, UserPlus } from 'lucide-react';
import Icon from '@/components/ui/AppIcon';

const ACTIONS = [
  {
    id: 'qa-wo',
    label: 'New Work Order',
    icon: Wrench,
    href: '/maintenance-work-orders',
    color: 'text-warning',
  },
  {
    id: 'qa-payment',
    label: 'Record Payment',
    icon: DollarSign,
    href: '/financial-management',
    color: 'text-success',
  },
  {
    id: 'qa-tenant',
    label: 'Add Tenant',
    icon: UserPlus,
    href: '/property-tenant-management',
    color: 'text-primary',
  },
  {
    id: 'qa-notice',
    label: 'Post Notice',
    icon: Bell,
    href: '/resident-portal',
    color: 'text-accent',
  },
  {
    id: 'qa-lease',
    label: 'New Lease',
    icon: FileText,
    href: '/property-tenant-management',
    color: 'text-info',
  },
];

export default function QuickActions() {
  return (
    <div className="card-base">
      <div className="px-5 py-4 border-b border-border">
        <h3 className="font-semibold text-base text-foreground">Quick Actions</h3>
      </div>
      <div className="p-4 space-y-2">
        {ACTIONS?.map(action => {
          const Icon = action?.icon;
          return (
            <Link
              key={action?.id}
              href={action?.href}
              className="flex items-center gap-3 px-4 py-3 rounded-xl hover:bg-muted transition-colors group"
            >
              <div className="w-9 h-9 rounded-lg bg-muted flex items-center justify-center group-hover:bg-border transition-colors">
                <Icon size={17} className={action?.color} />
              </div>
              <span className="text-sm font-semibold text-foreground">{action?.label}</span>
              <Plus
                size={14}
                className="text-muted-foreground ml-auto opacity-0 group-hover:opacity-100 transition-opacity"
              />
            </Link>
          );
        })}
      </div>
      {/* Occupancy mini-summary */}
      <div className="mx-4 mb-4 p-4 bg-muted rounded-xl">
        <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3">
          Unit Status Summary
        </p>
        {[
          { label: 'Occupied', count: 10, color: 'bg-success', pct: 83 },
          { label: 'Vacant', count: 1, color: 'bg-muted-foreground', pct: 8 },
          { label: 'Notice Given', count: 1, color: 'bg-warning', pct: 8 },
          { label: 'Maintenance', count: 1, color: 'bg-info', pct: 8 },
        ]?.map(row => (
          <div key={`summary-${row?.label}`} className="flex items-center gap-2 mb-1.5">
            <div className={`w-2 h-2 rounded-full ${row?.color}`} />
            <span className="text-xs text-muted-foreground flex-1">{row?.label}</span>
            <span className="text-xs font-bold font-tabular text-foreground">{row?.count}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
