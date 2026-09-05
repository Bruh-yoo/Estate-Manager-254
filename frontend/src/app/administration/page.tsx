'use client';
import React, { useState } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Settings,
  Users,
  Shield,
  FileText,
  Plus,
  Search,
  Edit2,
  Trash2,
  CheckCircle,
  XCircle,
  Bell,
  Globe,
  Database,
  Lock,
  Save,
  RefreshCw,
} from 'lucide-react';

const TABS = ['Settings', 'User Management', 'Role Management', 'System Logs'] as const;
type Tab = (typeof TABS)[number];

const USERS = [
  {
    id: 1,
    name: 'James Kariuki',
    email: 'admin@silverbirch.co.ke',
    role: 'admin',
    status: 'active',
    lastLogin: '2026-07-19 07:30',
    mfa: true,
  },
  {
    id: 2,
    name: 'Grace Wanjiku',
    email: 'finance@silverbirch.co.ke',
    role: 'finance',
    status: 'active',
    lastLogin: '2026-07-19 06:45',
    mfa: true,
  },
  {
    id: 3,
    name: 'Peter Mwangi',
    email: 'board@silverbirch.co.ke',
    role: 'board',
    status: 'active',
    lastLogin: '2026-07-18 20:10',
    mfa: false,
  },
  {
    id: 4,
    name: 'Omondi Kamau',
    email: 'security@silverbirch.co.ke',
    role: 'security',
    status: 'active',
    lastLogin: '2026-07-19 06:00',
    mfa: false,
  },
  {
    id: 5,
    name: 'Faith Njeri',
    email: 'member@silverbirch.co.ke',
    role: 'member',
    status: 'active',
    lastLogin: '2026-07-17 14:22',
    mfa: false,
  },
  {
    id: 6,
    name: 'Samuel Otieno',
    email: 's.otieno@silverbirch.co.ke',
    role: 'member',
    status: 'inactive',
    lastLogin: '2026-06-30 09:15',
    mfa: false,
  },
];

const ROLES = [
  {
    id: 1,
    name: 'superadmin',
    label: 'Super Admin',
    users: 1,
    color: '#FF5252',
    permissions: ['All permissions'],
  },
  {
    id: 2,
    name: 'admin',
    label: 'Administrator',
    users: 2,
    color: '#F9B233',
    permissions: ['Members', 'Properties', 'Finance', 'Reports', 'Settings'],
  },
  {
    id: 3,
    name: 'finance',
    label: 'Finance Officer',
    users: 3,
    color: '#45D15A',
    permissions: ['Contributions', 'Payments', 'Finance', 'Reports'],
  },
  {
    id: 4,
    name: 'board',
    label: 'Board Member',
    users: 6,
    color: '#2DB7FF',
    permissions: ['Governance', 'Reports', 'Finance (view)'],
  },
  {
    id: 5,
    name: 'security',
    label: 'Security Officer',
    users: 4,
    color: '#C9CED6',
    permissions: ['Security Portal', 'Visitors', 'Incidents'],
  },
  {
    id: 6,
    name: 'member',
    label: 'Resident Member',
    users: 231,
    color: '#6CFF74',
    permissions: ['Member Portal', 'Profile', 'Visitor Registration'],
  },
];

const LOGS = [
  {
    id: 1,
    time: '07:32:14',
    user: 'admin@silverbirch.co.ke',
    action: 'LOGIN',
    resource: 'Auth',
    status: 'success',
    ip: '196.201.x.x',
  },
  {
    id: 2,
    time: '07:30:05',
    user: 'admin@silverbirch.co.ke',
    action: 'UPDATE',
    resource: 'Member #M-2026-001',
    status: 'success',
    ip: '196.201.x.x',
  },
  {
    id: 3,
    time: '07:15:33',
    user: 'finance@silverbirch.co.ke',
    action: 'CREATE',
    resource: 'Payment #PAY-7821',
    status: 'success',
    ip: '41.90.x.x',
  },
  {
    id: 4,
    time: '06:58:12',
    user: 'security@silverbirch.co.ke',
    action: 'LOGIN',
    resource: 'Auth',
    status: 'success',
    ip: '197.232.x.x',
  },
  {
    id: 5,
    time: '06:45:00',
    user: 'unknown@external.com',
    action: 'LOGIN',
    resource: 'Auth',
    status: 'failed',
    ip: '45.33.x.x',
  },
  {
    id: 6,
    time: '06:30:22',
    user: 'finance@silverbirch.co.ke',
    action: 'EXPORT',
    resource: 'Contributions Report',
    status: 'success',
    ip: '41.90.x.x',
  },
  {
    id: 7,
    time: '05:00:00',
    user: 'system',
    action: 'BACKUP',
    resource: 'Database',
    status: 'success',
    ip: 'internal',
  },
];

const containerVariants = { hidden: {}, visible: { transition: { staggerChildren: 0.07 } } };
const itemVariants = {
  hidden: { opacity: 0, y: 12 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

function SettingsTab() {
  const [notifications, setNotifications] = useState({
    email: true,
    sms: true,
    whatsapp: false,
    push: true,
  });
  const [saved, setSaved] = useState(false);

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      {/* General Settings */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold text-white flex items-center gap-2">
              <Globe size={15} style={{ color: '#45D15A' }} /> General Settings
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {[
              { label: 'Estate Name', value: 'SilverBirch Estate' },
              { label: 'Location', value: 'Karen, Nairobi, Kenya' },
              { label: 'Contact Email', value: 'admin@silverbirch.co.ke' },
              { label: 'Contact Phone', value: '+254 700 000 000' },
              { label: 'Currency', value: 'KES (Kenyan Shilling)' },
              { label: 'Timezone', value: 'Africa/Nairobi (EAT, UTC+3)' },
            ].map(field => (
              <div key={field.label} className="grid grid-cols-3 gap-4 items-center">
                <label className="text-xs text-white/50 col-span-1">{field.label}</label>
                <input
                  defaultValue={field.value}
                  className="col-span-2 px-3 py-2 rounded-lg text-sm text-white outline-none"
                  style={{ backgroundColor: '#0B1F16', border: '1px solid rgba(255,255,255,0.1)' }}
                />
              </div>
            ))}
          </CardContent>
        </Card>
      </motion.div>

      {/* Notification Settings */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold text-white flex items-center gap-2">
              <Bell size={15} style={{ color: '#2DB7FF' }} /> Notification Channels
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {(Object.entries(notifications) as [keyof typeof notifications, boolean][]).map(
              ([key, val]) => (
                <div
                  key={key}
                  className="flex items-center justify-between p-3 rounded-lg"
                  style={{ backgroundColor: 'rgba(255,255,255,0.04)' }}
                >
                  <span className="text-sm text-white capitalize">
                    {key === 'sms'
                      ? 'SMS'
                      : key === 'whatsapp'
                        ? 'WhatsApp'
                        : key.charAt(0).toUpperCase() + key.slice(1)}{' '}
                    Notifications
                  </span>
                  <button
                    onClick={() => setNotifications(prev => ({ ...prev, [key]: !val }))}
                    className="w-11 h-6 rounded-full transition-all relative"
                    style={{ backgroundColor: val ? '#45D15A' : 'rgba(255,255,255,0.15)' }}
                  >
                    <span
                      className="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-all"
                      style={{ left: val ? '22px' : '2px' }}
                    />
                  </button>
                </div>
              )
            )}
          </CardContent>
        </Card>
      </motion.div>

      {/* Security Settings */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold text-white flex items-center gap-2">
              <Lock size={15} style={{ color: '#F9B233' }} /> Security Settings
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {[
              { label: 'Require MFA for Admin', enabled: true },
              { label: 'Session Timeout (30 min)', enabled: true },
              { label: 'IP Whitelist', enabled: false },
              { label: 'Audit Log Retention (90 days)', enabled: true },
            ].map(s => (
              <div
                key={s.label}
                className="flex items-center justify-between p-3 rounded-lg"
                style={{ backgroundColor: 'rgba(255,255,255,0.04)' }}
              >
                <span className="text-sm text-white">{s.label}</span>
                <div
                  className="w-11 h-6 rounded-full relative"
                  style={{ backgroundColor: s.enabled ? '#45D15A' : 'rgba(255,255,255,0.15)' }}
                >
                  <span
                    className="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow"
                    style={{ left: s.enabled ? '22px' : '2px' }}
                  />
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </motion.div>

      <div className="flex justify-end">
        <Button
          onClick={handleSave}
          className="gap-2"
          style={{ backgroundColor: '#45D15A', color: '#07140D' }}
        >
          {saved ? <CheckCircle size={14} /> : <Save size={14} />}
          {saved ? 'Saved!' : 'Save Settings'}
        </Button>
      </div>
    </motion.div>
  );
}

function UserManagementTab() {
  const roleColor: Record<string, string> = {
    superadmin: '#FF5252',
    admin: '#F9B233',
    finance: '#45D15A',
    board: '#2DB7FF',
    security: '#C9CED6',
    member: '#6CFF74',
  };
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div className="flex items-center justify-between gap-3">
        <div
          className="flex items-center gap-2 px-3 py-2 rounded-lg flex-1 max-w-xs"
          style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.08)' }}
        >
          <Search size={14} className="text-white/30" />
          <input
            placeholder="Search users..."
            className="bg-transparent text-sm text-white placeholder-white/30 outline-none flex-1"
          />
        </div>
        <Button
          size="sm"
          className="gap-2"
          style={{ backgroundColor: '#45D15A', color: '#07140D' }}
        >
          <Plus size={14} /> Add User
        </Button>
      </div>
      <Card className="border-0 shadow-sm overflow-hidden" style={{ backgroundColor: '#10291D' }}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                {['User', 'Role', 'Status', 'MFA', 'Last Login', 'Actions'].map(h => (
                  <th
                    key={h}
                    className="px-4 py-3 text-left text-xs font-semibold text-white/40 uppercase tracking-wider"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {USERS.map((u, i) => (
                <motion.tr
                  key={u.id}
                  variants={itemVariants}
                  className="transition-colors hover:bg-white/5"
                  style={{
                    borderBottom:
                      i < USERS.length - 1 ? '1px solid rgba(255,255,255,0.05)' : 'none',
                  }}
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2.5">
                      <div
                        className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white flex-shrink-0"
                        style={{ background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }}
                      >
                        {u.name
                          .split(' ')
                          .map(n => n[0])
                          .join('')
                          .slice(0, 2)}
                      </div>
                      <div>
                        <p className="text-white text-xs font-semibold">{u.name}</p>
                        <p className="text-white/40 text-xs">{u.email}</p>
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className="text-xs px-2 py-0.5 rounded-full font-semibold capitalize"
                      style={{
                        backgroundColor: `${roleColor[u.role] ?? '#C9CED6'}20`,
                        color: roleColor[u.role] ?? '#C9CED6',
                      }}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className="text-xs px-2 py-0.5 rounded-full"
                      style={{
                        backgroundColor:
                          u.status === 'active' ? 'rgba(69,209,90,0.15)' : 'rgba(255,82,82,0.15)',
                        color: u.status === 'active' ? '#45D15A' : '#FF5252',
                      }}
                    >
                      {u.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {u.mfa ? (
                      <CheckCircle size={14} style={{ color: '#45D15A' }} />
                    ) : (
                      <XCircle size={14} style={{ color: '#FF5252' }} />
                    )}
                  </td>
                  <td className="px-4 py-3 text-white/40 text-xs">{u.lastLogin}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1">
                      <button className="p-1.5 rounded-lg text-white/30 hover:text-white hover:bg-white/10 transition-all">
                        <Edit2 size={13} />
                      </button>
                      <button className="p-1.5 rounded-lg text-white/30 hover:text-red-400 hover:bg-red-400/10 transition-all">
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </motion.div>
  );
}

function RoleManagementTab() {
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div className="flex items-center justify-between">
        <p className="text-sm text-white/50">{ROLES.length} roles configured</p>
        <Button
          size="sm"
          className="gap-2"
          style={{ backgroundColor: '#45D15A', color: '#07140D' }}
        >
          <Plus size={14} /> New Role
        </Button>
      </div>
      {ROLES.map(role => (
        <motion.div key={role.id} variants={itemVariants}>
          <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
            <CardContent className="p-5">
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center"
                    style={{ backgroundColor: `${role.color}20` }}
                  >
                    <Shield size={18} style={{ color: role.color }} />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-white">{role.label}</p>
                      <span
                        className="text-xs font-mono px-2 py-0.5 rounded-full"
                        style={{
                          backgroundColor: 'rgba(255,255,255,0.06)',
                          color: 'rgba(255,255,255,0.4)',
                        }}
                      >
                        {role.name}
                      </span>
                    </div>
                    <p className="text-xs text-white/40 mt-0.5">
                      {role.users} user{role.users !== 1 ? 's' : ''}
                    </p>
                  </div>
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  className="text-white/40 hover:text-white gap-1.5 text-xs"
                >
                  <Edit2 size={12} /> Edit
                </Button>
              </div>
              <div className="flex flex-wrap gap-2 mt-4">
                {role.permissions.map(perm => (
                  <span
                    key={perm}
                    className="text-xs px-2.5 py-1 rounded-full"
                    style={{
                      backgroundColor: `${role.color}15`,
                      color: role.color,
                      border: `1px solid ${role.color}30`,
                    }}
                  >
                    {perm}
                  </span>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </motion.div>
  );
}

function SystemLogsTab() {
  const statusColor = (s: string) => (s === 'success' ? '#45D15A' : '#FF5252');
  const actionColor = (a: string) => {
    if (a === 'LOGIN') return '#2DB7FF';
    if (a === 'CREATE') return '#45D15A';
    if (a === 'UPDATE') return '#F9B233';
    if (a === 'DELETE') return '#FF5252';
    return '#C9CED6';
  };
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div className="flex items-center justify-between">
        <p className="text-sm text-white/50">Showing today's audit logs</p>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            className="gap-2 border-white/20 text-white/70 hover:text-white"
          >
            <RefreshCw size={13} /> Refresh
          </Button>
          <Button
            size="sm"
            variant="outline"
            className="gap-2 border-white/20 text-white/70 hover:text-white"
          >
            <FileText size={13} /> Export
          </Button>
        </div>
      </div>
      <Card className="border-0 shadow-sm overflow-hidden" style={{ backgroundColor: '#10291D' }}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                {['Time', 'User', 'Action', 'Resource', 'IP', 'Status'].map(h => (
                  <th
                    key={h}
                    className="px-4 py-3 text-left text-xs font-semibold text-white/40 uppercase tracking-wider"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {LOGS.map((log, i) => (
                <motion.tr
                  key={log.id}
                  variants={itemVariants}
                  className="transition-colors hover:bg-white/5"
                  style={{
                    borderBottom: i < LOGS.length - 1 ? '1px solid rgba(255,255,255,0.05)' : 'none',
                  }}
                >
                  <td className="px-4 py-3 font-mono text-xs text-white/50">{log.time}</td>
                  <td className="px-4 py-3 text-xs text-white/70 max-w-[160px] truncate">
                    {log.user}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className="text-xs font-bold font-mono"
                      style={{ color: actionColor(log.action) }}
                    >
                      {log.action}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs text-white/60">{log.resource}</td>
                  <td className="px-4 py-3 font-mono text-xs text-white/40">{log.ip}</td>
                  <td className="px-4 py-3">
                    <span
                      className="text-xs px-2 py-0.5 rounded-full font-semibold"
                      style={{
                        backgroundColor: `${statusColor(log.status)}20`,
                        color: statusColor(log.status),
                      }}
                    >
                      {log.status}
                    </span>
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </motion.div>
  );
}

export default function AdministrationPage() {
  const [activeTab, setActiveTab] = useState<Tab>('Settings');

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
              {activeTab === 'Settings' && <SettingsTab />}
              {activeTab === 'User Management' && <UserManagementTab />}
              {activeTab === 'Role Management' && <RoleManagementTab />}
              {activeTab === 'System Logs' && <SystemLogsTab />}
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
