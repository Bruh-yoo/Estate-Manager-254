/**
 * Estate Manager — Dashboard Header (tenant name from linked estate profile).
 */
'use client';

import React from 'react';
import { MapPin } from 'lucide-react';
import { useEstateStore } from '@/store/estateStore';
import { getDefaultSilverBirchProfile } from '@/lib/estate/branding';

export default function DashboardHeader() {
  const profile = useEstateStore(s => s.profile) ?? getDefaultSilverBirchProfile();
  const displayName = profile.branding.display_name ?? profile.name;
  const tagline = profile.branding.tagline ?? '';

  return (
    <div className="flex items-start justify-between flex-wrap gap-4">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <MapPin size={14} style={{ color: 'var(--accent)' }} />
          <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            {displayName}
            {tagline ? ` — ${tagline}` : ''}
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
          {new Date().toLocaleDateString('en-KE', { month: 'long', year: 'numeric' })}
        </span>
        <button className="btn-primary text-sm py-2 px-4">Export Report</button>
      </div>
    </div>
  );
}
