'use client';
/**
 * SilverBirch Estate Manager — Administration Page
 *
 * BACKEND GAP (documented, not faked): the FastAPI backend currently exposes
 * no administration router (no user-management, role-management, settings, or
 * audit-log endpoints under /api/v1 — see backend/app/api/v1/api.py). The
 * previously hardcoded USERS / ROLES / LOGS mock data was removed because it
 * presented fabricated data as real. Each tab therefore renders an explicit
 * EmptyState until a backend administration API is implemented.
 */
import React, { useState } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Settings, Users, Shield, FileText, type LucideIcon } from 'lucide-react';
import EmptyState from '@/components/ui/EmptyState';

const TABS = ['Settings', 'User Management', 'Role Management', 'System Logs'] as const;
type Tab = (typeof TABS)[number];

const TAB_META: Record<Tab, { icon: LucideIcon; title: string; description: string }> = {
  Settings: {
    icon: Settings,
    title: 'No settings API yet',
    description:
      'The backend does not expose a settings endpoint (/api/v1/admin or similar is not implemented), so system settings cannot be loaded or edited yet.',
  },
  'User Management': {
    icon: Users,
    title: 'No user-management API yet',
    description:
      'The backend does not expose user listing/creation endpoints, so user accounts cannot be displayed or managed here yet.',
  },
  'Role Management': {
    icon: Shield,
    title: 'No role-management API yet',
    description:
      'Roles exist in the backend (superadmin, admin, finance, board, security, member) but there is no endpoint to list or edit role assignments, so this view cannot show live data yet.',
  },
  'System Logs': {
    icon: FileText,
    title: 'No audit-log API yet',
    description:
      'The backend does not expose an audit/system-log endpoint, so system activity cannot be displayed here yet.',
  },
};

export default function AdministrationPage() {
  const [activeTab, setActiveTab] = useState<Tab>('Settings');
  const meta = TAB_META[activeTab];

  return (
    <AppLayout activeRoute="/administration">
      <PageTransition>
        <div className="space-y-6">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #C9CED6, #8A9099)' }}
              >
                <Settings size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">Administration</h1>
                <p className="text-sm text-white/50">Settings · Users · Roles · Audit Logs</p>
              </div>
            </div>
          </div>

          <div
            className="flex gap-1 p-1 rounded-xl overflow-x-auto"
            style={{ backgroundColor: '#10291D' }}
          >
            {TABS.map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className="flex-shrink-0 py-2 px-3 rounded-lg text-sm font-medium transition-all duration-200"
                style={
                  activeTab === tab
                    ? { backgroundColor: '#45D15A', color: '#07140D' }
                    : { color: 'rgba(255,255,255,0.5)' }
                }
              >
                {tab}
              </button>
            ))}
          </div>

          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              <EmptyState icon={meta.icon} title={meta.title} description={meta.description} />
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
