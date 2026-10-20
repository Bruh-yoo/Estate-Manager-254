/**
 * SilverBirch Estate Manager — Dashboard Header
 * Shows current date, estate name, and quick summary.
 */
import React from 'react';
import { MapPin } from 'lucide-react';

export default function DashboardHeader() {
  return (
    <div className="flex items-start justify-between flex-wrap gap-4">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <MapPin size={14} style={{ color: 'var(--accent)' }} />
          <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            SilverBirch Estate Manager — Nairobi, Kenya
          </span>
        </div>
        <h1 className="text-2xl font-bold text-foreground">Administration Dashboard</h1>
        <p className="text-sm text-muted-foreground mt-0.5">
          Overview of estate operations, contributions, and maintenance
        </p>
      </div>
      <div className="flex items-center gap-2">
        <span
          className="px-3 py-1.5 rounded-lg text-xs font-semibold text-white"
          style={{ backgroundColor: 'var(--primary)' }}
        >
          July 2026
        </span>
        <button className="btn-primary text-sm py-2 px-4">Export Report</button>
      </div>
    </div>
  );
}
