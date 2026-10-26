/**
 * SilverBirch Estate Manager — Alerts Banner
 * Live arrears + maintenance alerts only (no demo copy).
 */
'use client';
import React, { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AlertTriangle, X, ChevronRight } from 'lucide-react';
import { financeApi } from '@/lib/api/finance';
import { dashboardApi } from '@/lib/api/dashboard';

interface AlertItem {
  id: string;
  type: 'critical' | 'warning';
  msg: string;
  href: string;
}

export default function AlertsBanner() {
  const [dismissed, setDismissed] = useState<string[]>([]);

  const { data: metrics } = useQuery({
    queryKey: ['finance-metrics'],
    queryFn: () => financeApi.getLevyMetrics(),
    staleTime: 60_000,
  });

  const { data: kpis } = useQuery({
    queryKey: ['dashboard-kpis'],
    queryFn: () => dashboardApi.getKpis(),
    staleTime: 60_000,
  });

  const alerts = useMemo(() => {
    const items: AlertItem[] = [];

    if (metrics && metrics.totalArrears > 0) {
      items.push({
        id: 'alert-arrears',
        type: 'warning',
        msg: `${metrics.overduePlotCount} plots with overdue contributions — KES ${Math.round(metrics.totalArrears).toLocaleString()} total arrears (Excel workbook balances)`,
        href: '/financial-management',
      });
    }

    if (kpis && kpis.critical_work_orders > 0) {
      items.push({
        id: 'alert-critical-wo',
        type: 'critical',
        msg: `${kpis.critical_work_orders} critical maintenance work order(s) open`,
        href: '/maintenance-work-orders',
      });
    }

    if (kpis && kpis.vacant_plots > 0) {
      items.push({
        id: 'alert-vacant',
        type: 'warning',
        msg: `${kpis.vacant_plots} vacant / unsold plots in registry`,
        href: '/properties',
      });
    }

    return items;
  }, [metrics, kpis]);

  const visible = alerts.filter(a => !dismissed.includes(a.id));
  if (visible.length === 0) return null;

  return (
    <div className="space-y-2">
      {visible.map(alert => (
        <div
          key={alert.id}
          className={`flex items-center gap-3 px-4 py-3 rounded-xl border ${
            alert.type === 'critical'
              ? 'bg-destructive/10 border-destructive/30'
              : 'bg-warning/10 border-warning/30'
          }`}
        >
          <AlertTriangle
            size={18}
            className={alert.type === 'critical' ? 'text-destructive' : 'text-warning'}
          />
          <a
            href={alert.href}
            className="flex-1 text-sm font-medium text-foreground hover:underline"
          >
            {alert.msg}
          </a>
          <ChevronRight size={16} className="text-muted-foreground shrink-0" />
          <button
            type="button"
            onClick={() => setDismissed(d => [...d, alert.id])}
            className="text-muted-foreground hover:text-foreground"
            aria-label="Dismiss alert"
          >
            <X size={16} />
          </button>
        </div>
      ))}
    </div>
  );
}
