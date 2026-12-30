'use client';

import React, { useCallback, useEffect, useState } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import EmptyState from '@/components/ui/EmptyState';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Settings,
  Users,
  Shield,
  FileText,
  CheckCircle2,
  AlertTriangle,
  Search,
  RefreshCw,
} from 'lucide-react';
import { adminApi, type AdminRole, type AdminUser } from '@/lib/api/admin';
import { auditApi, type AuditLogEntry, type VerifyChainResponse } from '@/lib/api/audit';
import { visitorApi, type VisitorRegistrationResponse } from '@/lib/api/visitor';
import { useAuthStore } from '@/store/authStore';

const TABS = [
  'Settings',
  'User Management',
  'Role Management',
  'Visitor Approvals',
  'System Logs',
] as const;
type Tab = (typeof TABS)[number];

export default function AdministrationPage() {
  const { user: currentUser } = useAuthStore();
  const [activeTab, setActiveTab] = useState<Tab>('Settings');

  // Estate settings state
  const [estateLoading, setEstateLoading] = useState(true);
  const [estateSaving, setEstateSaving] = useState(false);
  const [estateError, setEstateError] = useState<string | null>(null);
  const [estateMessage, setEstateMessage] = useState<string | null>(null);
  const [estateForm, setEstateForm] = useState({
    code: '',
    name: '',
    description: '',
    display_name: '',
    tagline: '',
    logo_url: '',
  });

  // Users & roles state
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [usersTotal, setUsersTotal] = useState(0);
  const [usersLoading, setUsersLoading] = useState(false);
  const [usersError, setUsersError] = useState<string | null>(null);
  const [userSearch, setUserSearch] = useState('');
  const [roles, setRoles] = useState<AdminRole[]>([]);
  const [rolesLoading, setRolesLoading] = useState(false);
  const [editingUserId, setEditingUserId] = useState<string | null>(null);
  const [selectedRoles, setSelectedRoles] = useState<string[]>([]);
  const [roleFeedback, setRoleFeedback] = useState<string | null>(null);

  // Audit logs & chain state
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [logsTotal, setLogsTotal] = useState(0);
  const [logsLoading, setLogsLoading] = useState(false);
  const [logsError, setLogsError] = useState<string | null>(null);
  const [actionFilter, setActionFilter] = useState('');
  const [chainResult, setChainResult] = useState<VerifyChainResponse | null>(null);
  const [chainLoading, setChainLoading] = useState(false);
  const [pendingVisitors, setPendingVisitors] = useState<VisitorRegistrationResponse[]>([]);
  const [visitorsLoading, setVisitorsLoading] = useState(false);
  const [visitorActionId, setVisitorActionId] = useState<number | null>(null);
  const [visitorsError, setVisitorsError] = useState<string | null>(null);

  const loadEstate = useCallback(async () => {
    setEstateLoading(true);
    setEstateError(null);
    try {
      const res = await adminApi.getEstateSettings();
      const e = res.estate;
      setEstateForm({
        code: e.code || '',
        name: e.name || '',
        description: e.description || '',
        display_name: e.branding?.display_name || '',
        tagline: e.branding?.tagline || '',
        logo_url: e.branding?.logo_url || '',
      });
    } catch (err: unknown) {
      setEstateError(err instanceof Error ? err.message : 'Unable to load estate settings');
    } finally {
      setEstateLoading(false);
    }
  }, []);

  const loadUsers = useCallback(async (searchTerm = '') => {
    setUsersLoading(true);
    setUsersError(null);
    try {
      const res = await adminApi.listUsers({
        search: searchTerm.trim() || undefined,
        limit: 50,
      });
      setUsers(res.items || []);
      setUsersTotal(res.total || 0);
    } catch (err: unknown) {
      setUsersError(err instanceof Error ? err.message : 'Unable to load users');
    } finally {
      setUsersLoading(false);
    }
  }, []);

  const loadRoles = useCallback(async () => {
    setRolesLoading(true);
    try {
      const res = await adminApi.listRoles();
      setRoles(res.items || []);
    } catch {
      setRoles([]);
    } finally {
      setRolesLoading(false);
    }
  }, []);

  const loadPendingVisitors = useCallback(async () => {
    setVisitorsLoading(true);
    setVisitorsError(null);
    try {
      setPendingVisitors(await visitorApi.listPending());
    } catch (err: unknown) {
      setVisitorsError(err instanceof Error ? err.message : 'Unable to load visitor requests');
    } finally {
      setVisitorsLoading(false);
    }
  }, []);

  const decideVisitor = async (registrationId: number, decision: 'approve' | 'reject') => {
    setVisitorActionId(registrationId);
    setVisitorsError(null);
    try {
      if (decision === 'approve') {
        await visitorApi.approve(registrationId);
      } else {
        await visitorApi.reject(registrationId);
      }
      setPendingVisitors(current => current.filter(visitor => visitor.id !== registrationId));
    } catch (err: unknown) {
      setVisitorsError(err instanceof Error ? err.message : 'Unable to update visitor request');
    } finally {
      setVisitorActionId(null);
    }
  };

  const loadLogs = useCallback(async (action = '') => {
    setLogsLoading(true);
    setLogsError(null);
    try {
      const res = await auditApi.listLogs({
        action: action.trim() || undefined,
        limit: 50,
      });
      setLogs(res.items || []);
      setLogsTotal(res.total || 0);
    } catch (err: unknown) {
      setLogsError(err instanceof Error ? err.message : 'Unable to load audit logs');
    } finally {
      setLogsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEstate();
  }, [loadEstate]);

  useEffect(() => {
    if (activeTab === 'User Management' || activeTab === 'Role Management') {
      loadUsers(userSearch);
      loadRoles();
    } else if (activeTab === 'Visitor Approvals') {
      loadPendingVisitors();
    } else if (activeTab === 'System Logs') {
      loadLogs(actionFilter);
    }
  }, [activeTab, loadUsers, loadRoles, loadLogs, loadPendingVisitors, userSearch, actionFilter]);

  const handleSaveEstate = async (e: React.FormEvent) => {
    e.preventDefault();
    setEstateSaving(true);
    setEstateError(null);
    setEstateMessage(null);
    try {
      await adminApi.updateEstateSettings({
        name: estateForm.name,
        description: estateForm.description,
        display_name: estateForm.display_name,
        tagline: estateForm.tagline,
        logo_url: estateForm.logo_url,
      });
      setEstateMessage('Estate settings updated.');
    } catch (err: unknown) {
      setEstateError(err instanceof Error ? err.message : 'Failed to save estate settings');
    } finally {
      setEstateSaving(false);
    }
  };

  const handleToggleUserStatus = async (target: AdminUser) => {
    setUsersError(null);
    try {
      const res = await adminApi.updateUserStatus(target.id, !target.is_active);
      setUsers(prev => prev.map(u => (u.id === target.id ? res.user : u)));
    } catch (err: unknown) {
      setUsersError(err instanceof Error ? err.message : 'Failed to update user status');
    }
  };

  const handleSaveUserRoles = async (userId: string) => {
    setRoleFeedback(null);
    setUsersError(null);
    try {
      const res = await adminApi.updateUserRoles(userId, selectedRoles);
      setUsers(prev => prev.map(u => (u.id === userId ? res.user : u)));
      setEditingUserId(null);
      setRoleFeedback('Role assignment updated.');
    } catch (err: unknown) {
      setUsersError(err instanceof Error ? err.message : 'Failed to update roles');
    }
  };

  const handleVerifyChain = async () => {
    setChainLoading(true);
    setLogsError(null);
    try {
      const res = await auditApi.verifyChain();
      setChainResult(res);
    } catch (err: unknown) {
      setLogsError(err instanceof Error ? err.message : 'Failed to verify audit hash chain');
    } finally {
      setChainLoading(false);
    }
  };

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
                type="button"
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
              {activeTab === 'Settings' && (
                <div
                  className="rounded-xl p-6 border border-white/10 space-y-4"
                  style={{ backgroundColor: '#10291D' }}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-lg font-semibold text-white">
                        Estate Profile & Branding
                      </h2>
                      <p className="text-xs text-white/50">
                        Manage tenant display identity ({estateForm.code || 'ESTATE'})
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={loadEstate}
                      className="text-xs text-white/70 hover:text-white flex items-center gap-1"
                    >
                      <RefreshCw size={14} /> Refresh
                    </button>
                  </div>

                  {estateError && (
                    <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/30 text-red-200 text-sm">
                      {estateError}
                    </div>
                  )}
                  {estateMessage && (
                    <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-sm">
                      {estateMessage}
                    </div>
                  )}

                  {estateLoading ? (
                    <p className="text-sm text-white/60">Loading estate settings...</p>
                  ) : (
                    <form
                      onSubmit={handleSaveEstate}
                      className="grid grid-cols-1 md:grid-cols-2 gap-4"
                    >
                      <label className="space-y-1 text-sm">
                        <span className="text-white/70">Estate Name</span>
                        <input
                          type="text"
                          required
                          value={estateForm.name}
                          onChange={e => setEstateForm({ ...estateForm, name: e.target.value })}
                          className="w-full rounded-lg px-3 py-2 bg-black/25 border border-white/10 text-white"
                        />
                      </label>
                      <label className="space-y-1 text-sm">
                        <span className="text-white/70">Display Name</span>
                        <input
                          type="text"
                          value={estateForm.display_name}
                          onChange={e =>
                            setEstateForm({ ...estateForm, display_name: e.target.value })
                          }
                          className="w-full rounded-lg px-3 py-2 bg-black/25 border border-white/10 text-white"
                        />
                      </label>
                      <label className="space-y-1 text-sm">
                        <span className="text-white/70">Tagline</span>
                        <input
                          type="text"
                          value={estateForm.tagline}
                          onChange={e => setEstateForm({ ...estateForm, tagline: e.target.value })}
                          className="w-full rounded-lg px-3 py-2 bg-black/25 border border-white/10 text-white"
                        />
                      </label>
                      <label className="space-y-1 text-sm">
                        <span className="text-white/70">Logo URL</span>
                        <input
                          type="text"
                          value={estateForm.logo_url}
                          onChange={e => setEstateForm({ ...estateForm, logo_url: e.target.value })}
                          placeholder="https://... or /assets/logo.png"
                          className="w-full rounded-lg px-3 py-2 bg-black/25 border border-white/10 text-white"
                        />
                      </label>
                      <label className="space-y-1 text-sm md:col-span-2">
                        <span className="text-white/70">Description</span>
                        <textarea
                          rows={2}
                          value={estateForm.description}
                          onChange={e =>
                            setEstateForm({ ...estateForm, description: e.target.value })
                          }
                          className="w-full rounded-lg px-3 py-2 bg-black/25 border border-white/10 text-white"
                        />
                      </label>
                      <div className="md:col-span-2 flex justify-end">
                        <button
                          type="submit"
                          disabled={estateSaving}
                          className="px-4 py-2 rounded-lg text-sm font-semibold disabled:opacity-50"
                          style={{ backgroundColor: '#45D15A', color: '#07140D' }}
                        >
                          {estateSaving ? 'Saving...' : 'Save Settings'}
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              )}

              {activeTab === 'User Management' && (
                <div
                  className="rounded-xl p-6 border border-white/10 space-y-4"
                  style={{ backgroundColor: '#10291D' }}
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <h2 className="text-lg font-semibold text-white">
                        User Accounts ({usersTotal})
                      </h2>
                      <p className="text-xs text-white/50">
                        Manage active status and MFA enrollment across your estate
                      </p>
                    </div>
                    <div className="relative">
                      <Search size={14} className="absolute left-3 top-2.5 text-white/40" />
                      <input
                        type="text"
                        placeholder="Search name or email..."
                        value={userSearch}
                        onChange={e => setUserSearch(e.target.value)}
                        className="pl-8 pr-3 py-1.5 rounded-lg bg-black/25 border border-white/10 text-sm text-white"
                      />
                    </div>
                  </div>

                  {usersError && (
                    <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/30 text-red-200 text-sm">
                      {usersError}
                    </div>
                  )}

                  {usersLoading ? (
                    <p className="text-sm text-white/60">Loading users...</p>
                  ) : users.length === 0 ? (
                    <EmptyState
                      icon={Users}
                      title="No matching users"
                      description="No user accounts match the current filter in this estate."
                    />
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-sm">
                        <thead>
                          <tr className="border-b border-white/10 text-white/50">
                            <th className="py-2 pr-3">User</th>
                            <th className="py-2 pr-3">Roles</th>
                            <th className="py-2 pr-3">MFA</th>
                            <th className="py-2 pr-3">Status</th>
                            <th className="py-2 text-right">Action</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5">
                          {users.map(u => (
                            <tr key={u.id} className="text-white/90">
                              <td className="py-3 pr-3">
                                <div className="font-medium">
                                  {u.first_name} {u.last_name}
                                </div>
                                <div className="text-xs text-white/50">{u.email}</div>
                              </td>
                              <td className="py-3 pr-3">
                                <div className="flex flex-wrap gap-1">
                                  {u.roles.map(r => (
                                    <span
                                      key={r}
                                      className="px-2 py-0.5 rounded-full text-xs bg-white/10 text-white/80"
                                    >
                                      {r}
                                    </span>
                                  ))}
                                </div>
                              </td>
                              <td className="py-3 pr-3 text-xs">
                                {u.mfa_enabled ? (
                                  <span className="text-emerald-400">Enabled</span>
                                ) : (
                                  <span className="text-amber-300">Not set</span>
                                )}
                              </td>
                              <td className="py-3 pr-3 text-xs">
                                {u.is_active ? (
                                  <span className="text-emerald-400">Active</span>
                                ) : (
                                  <span className="text-red-300">Disabled</span>
                                )}
                              </td>
                              <td className="py-3 text-right">
                                <button
                                  type="button"
                                  disabled={currentUser?.id === u.id}
                                  onClick={() => handleToggleUserStatus(u)}
                                  className="px-3 py-1 rounded-lg text-xs border border-white/15 hover:bg-white/10 disabled:opacity-40"
                                >
                                  {u.is_active ? 'Deactivate' : 'Activate'}
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'Role Management' && (
                <div className="space-y-4">
                  <div
                    className="rounded-xl p-6 border border-white/10 space-y-4"
                    style={{ backgroundColor: '#10291D' }}
                  >
                    <h2 className="text-lg font-semibold text-white">RBAC Roles</h2>
                    {rolesLoading ? (
                      <p className="text-sm text-white/60">Loading roles...</p>
                    ) : roles.length === 0 ? (
                      <EmptyState
                        icon={Shield}
                        title="No roles found"
                        description="RBAC roles have not been seeded yet."
                      />
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                        {roles.map(role => (
                          <div
                            key={role.id}
                            className="p-4 rounded-xl bg-black/20 border border-white/10 space-y-1"
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-semibold text-white">{role.name}</span>
                              <span className="text-[11px] px-2 py-0.5 rounded bg-white/10 text-white/60">
                                {role.is_system_role ? 'System' : 'Custom'}
                              </span>
                            </div>
                            <p className="text-xs text-white/50">
                              {role.description || 'Role permissions configured in RBAC matrix'}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div
                    className="rounded-xl p-6 border border-white/10 space-y-4"
                    style={{ backgroundColor: '#10291D' }}
                  >
                    <h3 className="text-base font-semibold text-white">Assign User Roles</h3>
                    {roleFeedback && (
                      <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-sm">
                        {roleFeedback}
                      </div>
                    )}
                    {usersError && (
                      <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/30 text-red-200 text-sm">
                        {usersError}
                      </div>
                    )}
                    <div className="space-y-2">
                      {users.map(u => {
                        const isEditing = editingUserId === u.id;
                        return (
                          <div
                            key={u.id}
                            className="p-3 rounded-lg bg-black/20 border border-white/10 flex flex-wrap items-center justify-between gap-3"
                          >
                            <div>
                              <div className="text-sm font-medium text-white">
                                {u.first_name} {u.last_name}{' '}
                                <span className="text-xs text-white/50">({u.email})</span>
                              </div>
                              {!isEditing ? (
                                <div className="text-xs text-white/60 mt-1">
                                  Roles: {u.roles.join(', ') || 'none'}
                                </div>
                              ) : (
                                <div className="flex flex-wrap gap-2 mt-2">
                                  {roles.map(r => (
                                    <label
                                      key={r.name}
                                      className="flex items-center gap-1.5 text-xs text-white/80"
                                    >
                                      <input
                                        type="checkbox"
                                        disabled={!r.assignable}
                                        checked={selectedRoles.includes(r.name)}
                                        onChange={e => {
                                          if (e.target.checked) {
                                            setSelectedRoles([...selectedRoles, r.name]);
                                          } else {
                                            setSelectedRoles(
                                              selectedRoles.filter(x => x !== r.name)
                                            );
                                          }
                                        }}
                                      />
                                      {r.name}
                                    </label>
                                  ))}
                                </div>
                              )}
                            </div>
                            <div className="flex gap-2">
                              {!isEditing ? (
                                <button
                                  type="button"
                                  onClick={() => {
                                    setEditingUserId(u.id);
                                    setSelectedRoles(u.roles);
                                  }}
                                  className="px-3 py-1 rounded-lg text-xs border border-white/15 text-white hover:bg-white/10"
                                >
                                  Edit Roles
                                </button>
                              ) : (
                                <>
                                  <button
                                    type="button"
                                    onClick={() => handleSaveUserRoles(u.id)}
                                    className="px-3 py-1 rounded-lg text-xs font-semibold"
                                    style={{ backgroundColor: '#45D15A', color: '#07140D' }}
                                  >
                                    Save
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => setEditingUserId(null)}
                                    className="px-3 py-1 rounded-lg text-xs border border-white/15 text-white/70"
                                  >
                                    Cancel
                                  </button>
                                </>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}

              {activeTab === 'Visitor Approvals' && (
                <section
                  className="rounded-xl border border-white/10 p-6 space-y-4"
                  style={{ backgroundColor: '#10291D' }}
                  aria-labelledby="pending-visitors-heading"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <h2
                        id="pending-visitors-heading"
                        className="text-lg font-semibold text-white"
                      >
                        Pending visitor requests
                      </h2>
                      <p className="text-sm text-white/60">
                        Review requests for this estate. Identity document details are not displayed
                        here.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={loadPendingVisitors}
                      disabled={visitorsLoading}
                      className="rounded-lg px-3 py-2 text-sm text-white disabled:opacity-50"
                      aria-label="Refresh pending visitor requests"
                    >
                      <RefreshCw size={16} />
                    </button>
                  </div>
                  {visitorsError && (
                    <p role="alert" className="text-sm text-red-300">
                      {visitorsError}
                    </p>
                  )}
                  {visitorsLoading ? (
                    <p role="status" className="text-sm text-white/70">
                      Loading pending requests…
                    </p>
                  ) : pendingVisitors.length === 0 ? (
                    <p className="text-sm text-white/70">No pending visitor requests.</p>
                  ) : (
                    <ul className="space-y-3">
                      {pendingVisitors.map(visitor => (
                        <li
                          key={visitor.id}
                          className="flex flex-col justify-between gap-3 rounded-lg border border-white/10 p-4 sm:flex-row sm:items-center"
                        >
                          <div>
                            <p className="font-medium text-white">{visitor.visitor_name}</p>
                            <p className="text-sm text-white/60">{visitor.purpose}</p>
                            <p className="text-xs text-white/50">
                              Expected {new Date(visitor.expected_check_in).toLocaleString()}
                            </p>
                          </div>
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => decideVisitor(visitor.id, 'approve')}
                              disabled={visitorActionId !== null}
                              className="rounded-lg bg-emerald-500 px-3 py-2 text-sm font-medium text-black disabled:opacity-50"
                            >
                              Approve
                            </button>
                            <button
                              type="button"
                              onClick={() => decideVisitor(visitor.id, 'reject')}
                              disabled={visitorActionId !== null}
                              className="rounded-lg border border-red-300/40 px-3 py-2 text-sm text-red-200 disabled:opacity-50"
                            >
                              Reject
                            </button>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              )}

              {activeTab === 'System Logs' && (
                <div
                  className="rounded-xl p-6 border border-white/10 space-y-4"
                  style={{ backgroundColor: '#10291D' }}
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <h2 className="text-lg font-semibold text-white">
                        Audit & Security Logs ({logsTotal})
                      </h2>
                      <p className="text-xs text-white/50">
                        Redacted, SHA-256 hash-chained activity ledger
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <input
                        type="text"
                        placeholder="Filter by action..."
                        value={actionFilter}
                        onChange={e => setActionFilter(e.target.value)}
                        className="px-3 py-1.5 rounded-lg bg-black/25 border border-white/10 text-sm text-white"
                      />
                      <button
                        type="button"
                        onClick={handleVerifyChain}
                        disabled={chainLoading}
                        className="px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5"
                        style={{ backgroundColor: '#45D15A', color: '#07140D' }}
                      >
                        <Shield size={14} />
                        {chainLoading ? 'Verifying...' : 'Verify Hash Chain'}
                      </button>
                    </div>
                  </div>

                  {chainResult && (
                    <div
                      className={`p-3 rounded-lg border text-sm flex items-center gap-2 ${
                        chainResult.valid
                          ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-200'
                          : 'bg-red-500/15 border-red-500/30 text-red-200'
                      }`}
                    >
                      {chainResult.valid ? <CheckCircle2 size={16} /> : <AlertTriangle size={16} />}
                      <span>
                        {chainResult.valid
                          ? `Audit chain verified (${chainResult.entries_checked} entries, mode: ${chainResult.verification_mode})`
                          : `Audit chain integrity check failed (${chainResult.entries_checked} entries inspected)`}
                      </span>
                    </div>
                  )}

                  {logsError && (
                    <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/30 text-red-200 text-sm">
                      {logsError}
                    </div>
                  )}

                  {logsLoading ? (
                    <p className="text-sm text-white/60">Loading audit logs...</p>
                  ) : logs.length === 0 ? (
                    <EmptyState
                      icon={FileText}
                      title="No audit events yet"
                      description="No matching audit events have been recorded for this estate."
                    />
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-white/10 text-white/50">
                            <th className="py-2 pr-3">Time</th>
                            <th className="py-2 pr-3">Action</th>
                            <th className="py-2 pr-3">Resource</th>
                            <th className="py-2 pr-3">IP</th>
                            <th className="py-2 pr-3">Risk</th>
                            <th className="py-2">Hash Digest</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5">
                          {logs.map(entry => (
                            <tr key={entry.id} className="text-white/85">
                              <td className="py-2.5 pr-3 whitespace-nowrap text-white/60">
                                {entry.created_at
                                  ? new Date(entry.created_at).toLocaleString()
                                  : '—'}
                              </td>
                              <td className="py-2.5 pr-3 font-mono text-emerald-300">
                                {entry.action}
                              </td>
                              <td className="py-2.5 pr-3">
                                {entry.resource_type || '—'}
                                {entry.resource_id ? `:${entry.resource_id.slice(0, 12)}` : ''}
                              </td>
                              <td className="py-2.5 pr-3 font-mono text-white/60">
                                {entry.ip_address || '—'}
                              </td>
                              <td className="py-2.5 pr-3">{entry.risk_score.toFixed(1)}</td>
                              <td className="py-2.5 font-mono text-white/50">
                                {entry.entry_hash ? `${entry.entry_hash.slice(0, 14)}…` : '—'}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
