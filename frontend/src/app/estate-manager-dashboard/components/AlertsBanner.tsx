/**
 * SilverBirch Estate Manager — Alerts Banner
 * Shows urgent notices at the top of the admin dashboard.
 */
'use client';
import React, { useState } from 'react';
import { AlertTriangle, X, ChevronRight } from 'lucide-react';

const ALERTS = [
  { id: 'alert-1', type: 'critical', msg: 'WO-2026-0047: Burst geyser A201 — contractor on site', href: '/maintenance-work-orders' },
  { id: 'alert-2', type: 'warning', msg: 'Gate motor approval pending board sign-off (KES 68,000)', href: '/board-portal' },
  { id: 'alert-3', type: 'warning', msg: '4 plots with overdue contributions — KES 323,000 total arrears', href: '/financial-management' },
];

export default function AlertsBanner() {
  const [dismissed, setDismissed] = useState<string[]>([]);
  const visible = ALERTS.filter((a) => !dismissed.includes(a.id));
  if (visible.length === 0) return null;

  return (
    <div className="space-y-2">
      {visible.map((alert) => (
        <div
          key={alert.id}
          className="flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium"
          style={{
            backgroundColor: alert.type === 'critical' ? '#FFEBEE' : '#FFFDE7',
            borderLeft: `4px solid ${alert.type === 'critical' ? 'var(--danger)' : 'var(--warning)'}`,
          }}
        >
          <AlertTriangle size={16} style={{ color: alert.type === 'critical' ? 'var(--danger)' : 'var(--warning)', flexShrink: 0 }} />
          <span className="flex-1 text-foreground">{alert.msg}</span>
          <a href={alert.href} className="flex items-center gap-1 text-xs font-semibold hover:underline flex-shrink-0"
            style={{ color: alert.type === 'critical' ? 'var(--danger)' : '#E65100' }}>
            View <ChevronRight size={12} />
          </a>
          <button
            onClick={() => setDismissed((d) => [...d, alert.id])}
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