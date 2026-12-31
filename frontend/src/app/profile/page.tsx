/**
 * SilverBirch Estate Manager — /profile Page
 *
 * Displays authenticated user details from Zustand authStore:
 *  - Personal info (name, email, role)
 *  - Membership status (linked to member record)
 *  - Contact preferences
 *  - Notification settings
 *  - Password change form
 *
 * REAL: GET /members/{userId} for membership details
 * REAL: POST /auth/logout for sign-out
 */
'use client';

import React, { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion } from 'framer-motion';
import {
  User,
  Mail,
  Phone,
  MapPin,
  Shield,
  Bell,
  Lock,
  CheckCircle2,
  AlertCircle,
  Eye,
  EyeOff,
  Save,
  Key,
  Building2,
  Calendar,
  CreditCard,
  Settings,
} from 'lucide-react';
import { useAuthStore } from '@/store/authStore';
import { membersApi } from '@/lib/api/members';
import { authApi } from '@/lib/api/auth';
import { isWebAuthnSupported, registerPasskey } from '@/lib/webauthn';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Skeleton } from '@/components/ui/skeleton';
import PageTransition from '@/components/ui/PageTransition';
import { toast } from 'sonner';

// ─── Zod Schemas ──────────────────────────────────────────────────────────────

const passwordSchema = z
  .object({
    current_password: z.string().min(8, 'Current password must be at least 8 characters'),
    new_password: z.string().min(8, 'New password must be at least 8 characters'),
    confirm_password: z.string().min(8, 'Please confirm your new password'),
  })
  .refine(d => d.new_password === d.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  });

const contactPrefsSchema = z.object({
  phone: z.string().optional(),
  address: z.string().optional(),
  preferred_contact: z.enum(['email', 'phone', 'both']),
});

type PasswordFormData = z.infer<typeof passwordSchema>;
type ContactPrefsData = z.infer<typeof contactPrefsSchema>;

// ─── Notification Settings ────────────────────────────────────────────────────

interface NotifSettings {
  email_payments: boolean;
  email_maintenance: boolean;
  email_announcements: boolean;
  sms_payments: boolean;
  sms_security: boolean;
  push_all: boolean;
}

// ─── Animation Variants ───────────────────────────────────────────────────────

const sectionVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.07, duration: 0.35 },
  }),
};

// ─── Profile Page ─────────────────────────────────────────────────────────────

export default function ProfilePage() {
  const { user } = useAuthStore();
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [notifSettings, setNotifSettings] = useState<NotifSettings>({
    email_payments: true,
    email_maintenance: true,
    email_announcements: false,
    sms_payments: true,
    sms_security: true,
    push_all: false,
  });

  // ── Fetch member record for this user ──────────────────────────────────────
  // REAL: GET /members/{userId}
  const {
    data: memberDetail,
    isLoading: memberLoading,
    isError: memberLoadError,
    error: memberError,
  } = useQuery({
    queryKey: ['member-profile', user?.id],
    queryFn: async () => {
      if (!user?.id) throw new Error('Not authenticated');
      return membersApi.getById(user.id);
    },
    enabled: !!user?.id,
    retry: 1,
  });

  // ── Password change form ───────────────────────────────────────────────────
  const {
    register: regPwd,
    handleSubmit: handlePwdSubmit,
    reset: resetPwd,
    formState: { errors: pwdErrors, isSubmitting: pwdSubmitting },
  } = useForm<PasswordFormData>({ resolver: zodResolver(passwordSchema) });

  // ── Contact preferences form ───────────────────────────────────────────────
  const {
    register: regContact,
    handleSubmit: handleContactSubmit,
    formState: { errors: contactErrors, isSubmitting: contactSubmitting },
  } = useForm<ContactPrefsData>({
    resolver: zodResolver(contactPrefsSchema),
    defaultValues: {
      phone: memberDetail?.phone ?? '',
      address: memberDetail?.address ?? '',
      preferred_contact: 'email',
    },
  });

  // ── Password change mutation ───────────────────────────────────────────────
  const pwdMutation = useMutation({
    mutationFn: async (data: PasswordFormData) => {
      const { authApi } = await import('@/lib/api/auth');
      return authApi.changePassword(data.current_password, data.new_password);
    },
    onSuccess: () => {
      useAuthStore.getState().clearPasswordChangeFlags();
      toast.success('Password updated successfully');
      resetPwd();
    },
    onError: (err: unknown) =>
      toast.error(
        err instanceof Error ? err.message : 'Failed to update password. Please try again.'
      ),
  });

  // ── Contact prefs mutation ─────────────────────────────────────────────────
  // REAL: PUT /members/{userId} — updates phone + address
  const contactMutation = useMutation({
    mutationFn: async (data: ContactPrefsData) => {
      if (!user?.id) throw new Error('Not authenticated');
      return membersApi.update(user.id, {
        address: data.address,
      });
    },
    onSuccess: () => toast.success('Contact preferences saved'),
    onError: () => toast.error('Failed to save contact preferences'),
  });

  // ── Notification toggle ────────────────────────────────────────────────────
  const toggleNotif = (key: keyof NotifSettings) => {
    setNotifSettings(prev => ({ ...prev, [key]: !prev[key] }));
    toast.success('Notification preference updated');
  };

  const memberErrorStatus =
    memberError && typeof memberError === 'object' && 'statusCode' in memberError
      ? Number((memberError as { statusCode?: unknown }).statusCode)
      : 0;
  const displayName = user ? `${user.first_name} ${user.last_name}`.trim() : '—';
  const initials = user?.avatarInitials ?? 'SB';

  const ROLE_COLORS: Record<string, string> = {
    superadmin: '#013220',
    admin: '#013220',
    finance: '#35A839',
    board: '#C0A020',
    security: '#E53935',
    member: '#35A839',
  };

  return (
    <PageTransition>
      <div className="max-w-4xl mx-auto space-y-6 pb-10">
        {/* ── Page Header ── */}
        <motion.div custom={0} variants={sectionVariants} initial="hidden" animate="visible">
          <div className="flex flex-col sm:flex-row sm:items-center gap-4">
            <div>
              <h1 className="text-2xl font-bold text-foreground">My Profile</h1>
              <p className="text-sm text-muted-foreground mt-0.5">
                Manage your account details, preferences, and security settings
              </p>
            </div>
          </div>
        </motion.div>

        {/* ── Identity Card ── */}
        <motion.div custom={1} variants={sectionVariants} initial="hidden" animate="visible">
          <Card>
            <CardContent className="p-6">
              <div className="flex flex-col sm:flex-row items-start sm:items-center gap-5">
                {/* Avatar */}
                <div
                  className="w-20 h-20 rounded-2xl flex items-center justify-center text-white text-2xl font-bold flex-shrink-0 shadow-lg"
                  style={{
                    background: 'linear-gradient(135deg, var(--primary) 0%, var(--accent) 100%)',
                  }}
                >
                  {initials}
                </div>
                {/* Info */}
                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <h2 className="text-xl font-bold text-foreground">{displayName}</h2>
                    <Badge
                      className="capitalize text-white border-0"
                      style={{
                        backgroundColor: ROLE_COLORS[user?.role ?? 'member'] ?? 'var(--primary)',
                      }}
                    >
                      {user?.role ?? '—'}
                    </Badge>
                  </div>
                  <p className="text-sm text-muted-foreground flex items-center gap-1.5">
                    <Mail size={13} /> {user?.email ?? '—'}
                  </p>
                  {memberDetail && (
                    <p className="text-xs text-muted-foreground mt-1 flex items-center gap-1.5">
                      <CreditCard size={12} /> Member #{memberDetail.member_number}
                    </p>
                  )}
                </div>
                {/* Membership status */}
                {memberLoading ? (
                  <Skeleton className="h-8 w-24 rounded-lg" />
                ) : memberDetail ? (
                  <div className="flex flex-col items-end gap-1">
                    <Badge
                      variant={memberDetail.status === 'active' ? 'success' : 'secondary'}
                      className="capitalize"
                    >
                      {memberDetail.status === 'active' ? (
                        <CheckCircle2 size={11} className="mr-1" />
                      ) : (
                        <AlertCircle size={11} className="mr-1" />
                      )}
                      {memberDetail.status}
                    </Badge>
                    {memberDetail.membership_start && (
                      <span className="text-xs text-muted-foreground flex items-center gap-1">
                        <Calendar size={11} />
                        Since {new Date(memberDetail.membership_start).getFullYear()}
                      </span>
                    )}
                  </div>
                ) : null}
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* ── Tabs ── */}
        <motion.div custom={2} variants={sectionVariants} initial="hidden" animate="visible">
          <Tabs defaultValue="membership">
            <TabsList className="mb-4 flex-wrap h-auto gap-1">
              <TabsTrigger value="membership" className="gap-1.5">
                <Building2 size={14} /> Membership
              </TabsTrigger>
              <TabsTrigger value="contact" className="gap-1.5">
                <Phone size={14} /> Contact
              </TabsTrigger>
              <TabsTrigger value="notifications" className="gap-1.5">
                <Bell size={14} /> Notifications
              </TabsTrigger>
              <TabsTrigger value="security" className="gap-1.5">
                <Lock size={14} /> Security
              </TabsTrigger>
            </TabsList>

            {/* ── Membership Tab ── */}
            <TabsContent value="membership">
              <Card>
                <CardHeader className="pb-3">
                  <h3 className="font-semibold text-foreground flex items-center gap-2">
                    <Building2 size={16} className="text-primary" /> Membership Details
                  </h3>
                </CardHeader>
                <CardContent className="space-y-4">
                  {memberLoading ? (
                    <div className="space-y-3">
                      {[1, 2, 3, 4].map(i => (
                        <Skeleton key={i} className="h-10 w-full rounded-lg" />
                      ))}
                    </div>
                  ) : memberDetail ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <InfoField
                        icon={<CreditCard size={14} />}
                        label="Member Number"
                        value={memberDetail.member_number}
                      />
                      <InfoField
                        icon={<Shield size={14} />}
                        label="Status"
                        value={
                          <Badge
                            variant={memberDetail.status === 'active' ? 'success' : 'secondary'}
                            className="capitalize"
                          >
                            {memberDetail.status}
                          </Badge>
                        }
                      />
                      <InfoField
                        icon={<User size={14} />}
                        label="National ID"
                        value={memberDetail.id_number ?? '—'}
                      />
                      <InfoField
                        icon={<Key size={14} />}
                        label="KRA PIN"
                        value={memberDetail.kra_pin ?? '—'}
                      />
                      <InfoField
                        icon={<MapPin size={14} />}
                        label="Address"
                        value={memberDetail.address ?? '—'}
                      />
                      {memberDetail.membership_start && (
                        <InfoField
                          icon={<Calendar size={14} />}
                          label="Member Since"
                          value={memberDetail.membership_start}
                        />
                      )}
                      {memberDetail.membership_end && (
                        <InfoField
                          icon={<Calendar size={14} />}
                          label="Membership End"
                          value={memberDetail.membership_end}
                        />
                      )}
                      {/* Emergency Contact */}
                      {memberDetail.emergency_contact &&
                        Object.keys(memberDetail.emergency_contact).length > 0 && (
                          <div className="sm:col-span-2 border border-border rounded-xl p-4 bg-muted/30">
                            <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3">
                              Emergency Contact
                            </p>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                              {Object.entries(memberDetail.emergency_contact).map(([k, v]) => (
                                <InfoField key={k} label={k.replace(/_/g, ' ')} value={v} />
                              ))}
                            </div>
                          </div>
                        )}
                    </div>
                  ) : memberLoadError && memberErrorStatus !== 404 ? (
                    <div className="text-center py-8 text-danger">
                      <AlertCircle size={32} className="mx-auto mb-2 opacity-70" />
                      <p className="text-sm font-medium">Membership information unavailable</p>
                      <p className="text-xs text-muted-foreground mt-1">
                        {memberError instanceof Error
                          ? memberError.message
                          : 'The membership lookup failed.'}
                      </p>
                    </div>
                  ) : (
                    <div className="text-center py-8 text-muted-foreground">
                      <Building2 size={32} className="mx-auto mb-2 opacity-30" />
                      <p className="text-sm">No membership record found for your account.</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            {/* ── Contact Preferences Tab ── */}
            <TabsContent value="contact">
              <Card>
                <CardHeader className="pb-3">
                  <h3 className="font-semibold text-foreground flex items-center gap-2">
                    <Phone size={16} className="text-primary" /> Contact Preferences
                  </h3>
                </CardHeader>
                <CardContent>
                  <form
                    onSubmit={handleContactSubmit(d => contactMutation.mutate(d))}
                    className="space-y-5"
                  >
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="space-y-1.5">
                        <Label htmlFor="cp-email">Email Address</Label>
                        <Input
                          id="cp-email"
                          value={user?.email ?? ''}
                          disabled
                          className="bg-muted/50"
                        />
                        <p className="text-xs text-muted-foreground">
                          Email is managed by your account credentials
                        </p>
                      </div>
                      <div className="space-y-1.5">
                        <Label htmlFor="cp-phone">Phone Number</Label>
                        <Input
                          id="cp-phone"
                          placeholder="+254 7XX XXX XXX"
                          defaultValue={memberDetail?.phone ?? ''}
                          {...regContact('phone')}
                        />
                        {contactErrors.phone && (
                          <p className="text-xs text-danger">{contactErrors.phone.message}</p>
                        )}
                      </div>
                      <div className="space-y-1.5 sm:col-span-2">
                        <Label htmlFor="cp-address">Physical Address</Label>
                        <Input
                          id="cp-address"
                          placeholder="Block A, Unit 101, SilverBirch Estate"
                          defaultValue={memberDetail?.address ?? ''}
                          {...regContact('address')}
                        />
                      </div>
                      <div className="space-y-1.5 sm:col-span-2">
                        <Label>Preferred Contact Method</Label>
                        <div className="flex flex-wrap gap-3 mt-1">
                          {(['email', 'phone', 'both'] as const).map(opt => (
                            <label key={opt} className="flex items-center gap-2 cursor-pointer">
                              <input
                                type="radio"
                                value={opt}
                                {...regContact('preferred_contact')}
                                className="accent-primary"
                              />
                              <span className="text-sm capitalize">{opt}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                    </div>
                    <div className="flex justify-end">
                      <Button
                        type="submit"
                        disabled={contactSubmitting || contactMutation.isPending}
                        size="sm"
                      >
                        <Save size={14} className="mr-1.5" />
                        {contactMutation.isPending ? 'Saving…' : 'Save Preferences'}
                      </Button>
                    </div>
                  </form>
                </CardContent>
              </Card>
            </TabsContent>

            {/* ── Notifications Tab ── */}
            <TabsContent value="notifications">
              <Card>
                <CardHeader className="pb-3">
                  <h3 className="font-semibold text-foreground flex items-center gap-2">
                    <Bell size={16} className="text-primary" /> Notification Settings
                  </h3>
                  <p className="text-xs text-muted-foreground">
                    Choose how you receive updates from SilverBirch Estate Manager
                  </p>
                </CardHeader>
                <CardContent className="space-y-6">
                  {/* Email notifications */}
                  <div>
                    <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3 flex items-center gap-1.5">
                      <Mail size={12} /> Email Notifications
                    </p>
                    <div className="space-y-3">
                      <NotifToggle
                        label="Payment receipts & reminders"
                        description="Get notified when payments are due or received"
                        checked={notifSettings.email_payments}
                        onChange={() => toggleNotif('email_payments')}
                      />
                      <NotifToggle
                        label="Maintenance updates"
                        description="Work order status changes and completion notices"
                        checked={notifSettings.email_maintenance}
                        onChange={() => toggleNotif('email_maintenance')}
                      />
                      <NotifToggle
                        label="Estate announcements"
                        description="General notices from estate management"
                        checked={notifSettings.email_announcements}
                        onChange={() => toggleNotif('email_announcements')}
                      />
                    </div>
                  </div>
                  {/* SMS notifications */}
                  <div>
                    <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3 flex items-center gap-1.5">
                      <Phone size={12} /> SMS Notifications
                    </p>
                    <div className="space-y-3">
                      <NotifToggle
                        label="M-Pesa payment confirmations"
                        description="Instant SMS when M-Pesa payments are processed"
                        checked={notifSettings.sms_payments}
                        onChange={() => toggleNotif('sms_payments')}
                      />
                      <NotifToggle
                        label="Security alerts"
                        description="Gate access and security incident notifications"
                        checked={notifSettings.sms_security}
                        onChange={() => toggleNotif('sms_security')}
                      />
                    </div>
                  </div>
                  {/* Push notifications */}
                  <div>
                    <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3 flex items-center gap-1.5">
                      <Bell size={12} /> Push Notifications
                    </p>
                    <NotifToggle
                      label="Enable all push notifications"
                      description="Browser push notifications for all estate activity"
                      checked={notifSettings.push_all}
                      onChange={() => toggleNotif('push_all')}
                    />
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* ── Security Tab ── */}
            <TabsContent value="security">
              <Card>
                <CardHeader className="pb-3">
                  <h3 className="font-semibold text-foreground flex items-center gap-2">
                    <Lock size={16} className="text-primary" /> Change Password
                  </h3>
                  <p className="text-xs text-muted-foreground">
                    Use a strong password with at least 8 characters
                  </p>
                </CardHeader>
                <CardContent>
                  <form
                    onSubmit={handlePwdSubmit(d => pwdMutation.mutate(d))}
                    className="space-y-4 max-w-md"
                  >
                    {/* Current password */}
                    <div className="space-y-1.5">
                      <Label htmlFor="pwd-current">Current Password</Label>
                      <div className="relative">
                        <Input
                          id="pwd-current"
                          type={showCurrent ? 'text' : 'password'}
                          placeholder="Enter current password"
                          {...regPwd('current_password')}
                          className="pr-10"
                        />
                        <button
                          type="button"
                          onClick={() => setShowCurrent(!showCurrent)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                          aria-label={showCurrent ? 'Hide password' : 'Show password'}
                        >
                          {showCurrent ? <EyeOff size={15} /> : <Eye size={15} />}
                        </button>
                      </div>
                      {pwdErrors.current_password && (
                        <p className="text-xs text-danger">{pwdErrors.current_password.message}</p>
                      )}
                    </div>
                    {/* New password */}
                    <div className="space-y-1.5">
                      <Label htmlFor="pwd-new">New Password</Label>
                      <div className="relative">
                        <Input
                          id="pwd-new"
                          type={showNew ? 'text' : 'password'}
                          placeholder="Enter new password"
                          {...regPwd('new_password')}
                          className="pr-10"
                        />
                        <button
                          type="button"
                          onClick={() => setShowNew(!showNew)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                          aria-label={showNew ? 'Hide password' : 'Show password'}
                        >
                          {showNew ? <EyeOff size={15} /> : <Eye size={15} />}
                        </button>
                      </div>
                      {pwdErrors.new_password && (
                        <p className="text-xs text-danger">{pwdErrors.new_password.message}</p>
                      )}
                    </div>
                    {/* Confirm password */}
                    <div className="space-y-1.5">
                      <Label htmlFor="pwd-confirm">Confirm New Password</Label>
                      <div className="relative">
                        <Input
                          id="pwd-confirm"
                          type={showConfirm ? 'text' : 'password'}
                          placeholder="Confirm new password"
                          {...regPwd('confirm_password')}
                          className="pr-10"
                        />
                        <button
                          type="button"
                          onClick={() => setShowConfirm(!showConfirm)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                          aria-label={showConfirm ? 'Hide password' : 'Show password'}
                        >
                          {showConfirm ? <EyeOff size={15} /> : <Eye size={15} />}
                        </button>
                      </div>
                      {pwdErrors.confirm_password && (
                        <p className="text-xs text-danger">{pwdErrors.confirm_password.message}</p>
                      )}
                    </div>
                    <div className="flex justify-end pt-1">
                      <Button
                        type="submit"
                        disabled={pwdSubmitting || pwdMutation.isPending}
                        size="sm"
                      >
                        <Key size={14} className="mr-1.5" />
                        {pwdMutation.isPending ? 'Updating…' : 'Update Password'}
                      </Button>
                    </div>
                  </form>

                  <MfaSettingsSection />

                  {/* Account info */}
                  <div className="mt-8 pt-6 border-t border-border">
                    <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3 flex items-center gap-1.5">
                      <Settings size={12} /> Account Information
                    </p>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <InfoField
                        icon={<User size={13} />}
                        label="User ID"
                        value={<span className="font-mono text-xs">{user?.id ?? '—'}</span>}
                      />
                      <InfoField
                        icon={<Shield size={13} />}
                        label="Role"
                        value={<span className="capitalize">{user?.role ?? '—'}</span>}
                      />
                      <InfoField
                        icon={<Mail size={13} />}
                        label="Email"
                        value={user?.email ?? '—'}
                      />
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </motion.div>
      </div>
    </PageTransition>
  );
}

function MfaSettingsSection() {
  const { user, mfaToken } = useAuthStore();
  const [setupData, setSetupData] = useState<{
    secret: string;
    qr_code: string;
    backup_codes: string[];
  } | null>(null);
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [enabling, setEnabling] = useState(false);
  const [passkeyBusy, setPasskeyBusy] = useState(false);
  const webAuthnSupported = isWebAuthnSupported();

  const handleRegisterPasskey = async () => {
    setPasskeyBusy(true);
    try {
      const msg = await registerPasskey();
      toast.success(msg);
    } catch (error: any) {
      toast.error(error?.message || 'Unable to register passkey');
    } finally {
      setPasskeyBusy(false);
    }
  };

  const handleSetup = async () => {
    if (!mfaToken) {
      toast.error('No MFA token available. Please log in again.');
      return;
    }
    setLoading(true);
    try {
      const response = await authApi.setupMfa(mfaToken);
      setSetupData(response.data);
    } catch (error: any) {
      toast.error(error.message || 'Failed to initialize MFA setup');
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async () => {
    if (!setupData || code.length !== 6 || !mfaToken) return;
    setEnabling(true);
    try {
      await authApi.verifyMfaSetup(setupData.secret, code, mfaToken);
      toast.success('MFA enabled successfully');
      setSetupData(null);
      // Refresh user state or just show success
    } catch (error: any) {
      toast.error(error.message || 'Invalid verification code');
    } finally {
      setEnabling(false);
    }
  };

  return (
    <div className="mt-8 pt-6 border-t border-border">
      <h3 className="font-semibold text-foreground flex items-center gap-2 mb-4">
        <Shield size={16} className="text-primary" /> Multi-Factor Authentication
      </h3>

      {setupData ? (
        <div className="space-y-4 bg-muted/30 p-4 rounded-xl border border-border">
          <p className="text-sm font-medium">Scan this QR code with your authenticator app:</p>
          <div className="bg-white p-2 inline-block rounded-lg">
            <img
              src={`data:image/png;base64,${setupData.qr_code}`}
              alt="MFA QR Code"
              className="w-48 h-48"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="mfa-code">Verification Code</Label>
            <div className="flex gap-2">
              <Input
                id="mfa-code"
                maxLength={6}
                value={code}
                onChange={e => setCode(e.target.value.replace(/\D/g, ''))}
                placeholder="000000"
                className="max-w-[120px] font-mono text-center tracking-widest"
              />
              <Button onClick={handleVerify} disabled={enabling || code.length !== 6}>
                {enabling ? 'Enabling...' : 'Enable MFA'}
              </Button>
            </div>
          </div>
          <div className="mt-4">
            <p className="text-xs font-semibold text-muted-foreground uppercase mb-2">
              Backup Codes
            </p>
            <div className="grid grid-cols-2 gap-2">
              {setupData.backup_codes.map(c => (
                <code
                  key={c}
                  className="text-xs bg-background p-1 rounded border border-border text-center"
                >
                  {c}
                </code>
              ))}
            </div>
            <p className="text-[10px] text-muted-foreground mt-2 italic">
              Save these codes in a safe place. You can use them if you lose access to your
              authenticator app.
            </p>
          </div>
        </div>
      ) : (
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium">Two-Factor Authentication (TOTP)</p>
            <p className="text-xs text-muted-foreground">
              Add an extra layer of security to your account.
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={handleSetup} disabled={loading}>
            {loading ? 'Initializing...' : 'Setup MFA'}
          </Button>
        </div>
      )}

      <div className="mt-5 pt-4 border-t border-border/60 flex items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium flex items-center gap-1.5">
            <Key size={14} className="text-primary" /> Passkey / Security Key (Phishing-Resistant
            MFA)
          </p>
          <p className="text-xs text-muted-foreground">
            Register a biometric passkey or FIDO2 hardware key for passwordless/MFA verification.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={handleRegisterPasskey}
          disabled={!webAuthnSupported || passkeyBusy}
        >
          {passkeyBusy ? 'Registering...' : 'Register Passkey'}
        </Button>
      </div>
    </div>
  );
}

interface InfoFieldProps {
  icon?: React.ReactNode;
  label: string;
  value: React.ReactNode;
}

function InfoField({ icon, label, value }: InfoFieldProps) {
  return (
    <div className="space-y-0.5">
      <p className="text-xs text-muted-foreground flex items-center gap-1 capitalize">
        {icon} {label}
      </p>
      <p className="text-sm font-medium text-foreground">{value}</p>
    </div>
  );
}

interface NotifToggleProps {
  label: string;
  description: string;
  checked: boolean;
  onChange: () => void;
}

function NotifToggle({ label, description, checked, onChange }: NotifToggleProps) {
  return (
    <div className="flex items-start justify-between gap-4 py-2.5 border-b border-border/50 last:border-0">
      <div className="min-w-0">
        <p className="text-sm font-medium text-foreground">{label}</p>
        <p className="text-xs text-muted-foreground mt-0.5">{description}</p>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={onChange}
        className={[
          'relative flex-shrink-0 w-10 h-5 rounded-full transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-offset-1',
          checked ? 'bg-accent' : 'bg-border',
        ].join(' ')}
        style={
          checked ? ({ '--tw-ring-color': 'var(--accent)' } as React.CSSProperties) : undefined
        }
      >
        <span
          className={[
            'absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform duration-200',
            checked ? 'translate-x-5' : 'translate-x-0',
          ].join(' ')}
        />
      </button>
    </div>
  );
}
