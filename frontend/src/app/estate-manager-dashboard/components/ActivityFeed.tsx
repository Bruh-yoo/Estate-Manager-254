/**
 * SilverBirch Estate Manager — Activity Feed
 * Recent estate activity log on the admin dashboard.
 */
import React from 'react';
import { CreditCard, Wrench, Home, AlertCircle, CheckCircle, FileText } from 'lucide-react';
import Icon from '@/components/ui/AppIcon';

const ACTIVITIES = [
  {
    id: 'act-1',
    icon: CreditCard,
    color: '#35A839',
    bg: '#35A83920',
    msg: 'M-Pesa payment received — KES 46,000 from Fatuma Ali (D101)',
    time: '2h ago',
  },
  {
    id: 'act-2',
    icon: Wrench,
    color: '#E53935',
    bg: '#E5393520',
    msg: 'WO-2026-0047 updated — AquaFix on site, geyser replacement in progress',
    time: '3h ago',
  },
  {
    id: 'act-3',
    icon: AlertCircle,
    color: '#FFC107',
    bg: '#FFC10720',
    msg: 'Gate motor approval request submitted to board (KES 68,000)',
    time: '5h ago',
  },
  {
    id: 'act-4',
    icon: Home,
    color: '#1565C0',
    bg: '#1565C020',
    msg: 'New member registered — Plot B102 application received',
    time: '1d ago',
  },
  {
    id: 'act-5',
    icon: CheckCircle,
    color: '#35A839',
    bg: '#35A83920',
    msg: 'WO-2026-0042 closed — Blocked drain B101 resolved by AquaFix',
    time: '1d ago',
  },
  {
    id: 'act-6',
    icon: FileText,
    color: '#013220',
    bg: '#01322015',
    msg: 'AGM notice published — 5 August 2026 at 18:30',
    time: '2d ago',
  },
];

export default function ActivityFeed() {
  return (
    <div className="card-base p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-foreground">Recent Activity</h3>
        <button
          className="text-xs font-semibold hover:underline"
          style={{ color: 'var(--accent)' }}
        >
          View all
        </button>
      </div>
      <div className="space-y-3">
        {ACTIVITIES?.map(act => {
          const Icon = act?.icon;
          return (
            <div key={act?.id} className="flex items-start gap-3">
              <div
                className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
                style={{ backgroundColor: act?.bg }}
              >
                <Icon size={15} style={{ color: act?.color }} />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-sm text-foreground leading-snug">{act?.msg}</p>
                <p className="text-xs text-muted-foreground mt-0.5">{act?.time}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
