/**
 * SilverBirch Estate Manager — Alerts Banner
 * Live arrears alert from finance metrics + static operational alerts
 */
'use client';
import React, { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AlertTriangle, X, ChevronRight } from 'lucide-react';
import { financeApi } from '@/lib/api/finance';

interface AlertItem {
  id: string;
  type: 'critical' | 'warning';
  msg: string;
  href: string;
}

const STATIC_ALERTS: AlertItem[] = [
  {
    id: 'alert-1',
    type: 'critical',
    msg: 'WO-2026-0047: Burst geyser A201 — contractor on site',
    href: '/maintenance-work-orders',
  },
  {
    id: 'alert-2',
    type: 'warning',
    msg: 'Gate motor approval pending board sign-off (KES 68,000)',
    href: '/board-portal',
  },
];

export default function AlertsBanner() {
  const [dismissed, setDismissed] = useState<string[]>([]);

  const { data: metrics } = useQuery({
    queryKey: ['finance-metrics'],
    queryFn: () => financeApi.getLevyMetrics(),
    staleTime: 60_000,
  });

  const alerts = useMemo(() => {
    const items: AlertItem[] = [...STATIC_ALERTS];
    if (metrics && metrics.totalArrears > 0) {
      items.push({
        id: 'alert-arrears',
        type: 'warning',
        msg: `${metrics.overduePlotCount} plots with overdue contributions — KES ${Math.round(metrics.totalArrears).toLocaleString()} total arrears`,
        href: '/financial-management',
      });
    }
    return items;
  }, [metrics]);

  const visible = alerts.filter(a => !dismissed.includes(a.id));
  if (visible.length === 0) return null;

  return (
    <div className="space-y-2">
      {visible.map(alert => (
        <div
          key={alert.id}
          className="flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium"
          style={{
            backgroundColor: alert.type === 'critical' ? '#FFEBEE' : '#FFFDE7',
            borderLeft: `4px solid ${alert.type === 'critical' ? 'var(--danger)' : 'var(--warning)'}`,
          }}
        >
          <AlertTriangle
            size={16}
            style={{
              color: alert.type === 'critical' ? 'var(--danger)' : 'var(--warning)',
              flexShrink: 0,
            }}
          />
          <span className="flex-1 text-foreground">{alert.msg}</span>
          <a
            href={alert.href}
            className="flex items-center gap-1 text-xs font-semibold hover:underline flex-shrink-0"
            style={{ color: alert.type === 'critical' ? 'var(--danger)' : '#E65100' }}
          >
            View <ChevronRight size={12} />
          </a>
          <button
            onClick={() => setDismissed(d => [...d, alert.id])}
            className="p-0.5 rounded hover:bg-black/10 transition-colors flex-shrink-0"
            aria-label="Dismiss alert"
          >
            <X size={14} className="text-muted-foreground" />
          </button>
        </div>
      ))}
    </div>
  );
}
