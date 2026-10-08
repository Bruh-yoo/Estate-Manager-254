'use client';

/**
 * Access Restricted Page
 *
 * Displayed when a user selects a portal but lacks authorization.
 * Shows what portals the user CAN access based on their role.
 */
import React, { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { motion } from 'framer-motion';
import { ArrowLeft, Shield, AlertCircle } from 'lucide-react';
import { useAuthStore } from '@/store/authStore';
import { usePortal, PORTALS, PortalId } from '@/context/PortalContext';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import type { SilverBirchRole } from '@/types';

// Get portal name for display
function getPortalDisplayName(portalId: PortalId): string {
  return PORTALS[portalId].name;
}

// Get the portals a user can access based on their role
function getAccessiblePortals(role: SilverBirchRole): PortalId[] {
  const portals: PortalId[] = [];

  // Administration access
  if (['superadmin', 'admin', 'finance'].includes(role)) {
    portals.push('administration');
  }

  // Board access
  if (role === 'board') {
    portals.push('board');
  }

  // Resident access (members and security)
  if (['member', 'security'].includes(role)) {
    portals.push('resident');
  }

  return portals;
}

// Role display name
function getRoleDisplayName(role: SilverBirchRole): string {
  const names: Record<SilverBirchRole, string> = {
    superadmin: 'Super Administrator',
    admin: 'Administrator',
    finance: 'Finance Officer',
    board: 'Board Member',
    security: 'Security Officer',
    member: 'Resident Member',
  };
  return names[role] || role;
}

function LoadingState() {
  return (
    <div className="min-h-screen bg-[var(--bg-base)] flex items-center justify-center p-6">
      <div className="max-w-md w-full space-y-6">
        <Skeleton className="h-12 w-12 rounded-full bg-[var(--bg-card)]" />
        <Skeleton className="h-8 w-64 bg-[var(--bg-card)]" />
        <Skeleton className="h-20 w-full bg-[var(--bg-card)]" />
        <Skeleton className="h-32 w-full bg-[var(--bg-card)]" />
      </div>
    </div>
  );
}

function AccessiblePortalCard({ portal, onSelect }: { portal: PortalId; onSelect: () => void }) {
  const info = PORTALS[portal];

  return (
    <motion.button
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
      onClick={onSelect}
      className="glass-portal-card w-full p-5 text-left group cursor-pointer focus:outline-none"
      style={{ textAlign: 'left' }}
    >
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 rounded-xl bg-[var(--accent-soft)] border border-[var(--border-strong)] flex items-center justify-center text-[var(--accent)] flex-shrink-0">
          {info.icon}
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="text-lg font-semibold text-[var(--text-primary)] truncate">
            {info.name} Portal
          </h3>
          <p className="text-sm text-[var(--text-secondary)] mt-1">{info.description}</p>
          <p className="text-xs text-[var(--text-muted)] mt-2">{info.forWho}</p>
        </div>
      </div>
    </motion.button>
  );
}

export default function AccessRestrictedPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { isAuthenticated, user, isLoading } = useAuthStore();
  const { setSelectedPortal, clearSelection } = usePortal();

  // Get requested portal from URL
  const portalParam = searchParams.get('portal');
  const requestedPortal = portalParam && portalParam in PORTALS ? (portalParam as PortalId) : null;

  // Redirect if not authenticated
  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      const redirectUrl = requestedPortal ? `/?portal=${requestedPortal}` : '/';
      router.replace(redirectUrl);
    }
  }, [isAuthenticated, isLoading, requestedPortal, router]);

  if (isLoading) {
    return <LoadingState />;
  }

  if (!isAuthenticated || !user?.role) {
    return <LoadingState />;
  }

  const userRole = user.role as SilverBirchRole;
  const accessiblePortals = getAccessiblePortals(userRole);
  const requestedPortalInfo = requestedPortal ? PORTALS[requestedPortal] : null;

  const handleSelectPortal = (portalId: PortalId) => {
    setSelectedPortal(portalId);
    router.push(`/sign-up-login-screen?portal=${portalId}`);
  };

  const handleGoBack = () => {
    clearSelection();
    router.push('/');
  };

  return (
    <div className="min-h-screen bg-[var(--bg-base)]">
      {/* Ambient background */}
      <div className="fixed inset-0 pointer-events-none z-0" aria-hidden="true">
        <div className="ambient-orb ambient-orb-1" />
        <div className="ambient-orb ambient-orb-2" />
      </div>

      <main className="relative z-10 max-w-2xl mx-auto px-6 py-20">
        {/* Back button */}
        <motion.button
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          onClick={handleGoBack}
          className="flex items-center gap-2 text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors mb-8"
        >
          <ArrowLeft size={18} />
          Choose a different portal
        </motion.button>

        {/* Main content */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="glass p-8"
        >
          {/* Icon */}
          <div className="w-16 h-16 rounded-2xl bg-[var(--danger)]/10 border border-[var(--danger)]/30 flex items-center justify-center mx-auto mb-6">
            <AlertCircle size={32} className="text-[var(--danger)]" />
          </div>

          {/* Heading */}
          <h1 className="text-2xl font-bold text-[var(--text-primary)] text-center mb-2">
            Access Restricted
          </h1>

          <p className="text-[var(--text-secondary)] text-center mb-6">
            Your account doesn&apos;t have access to the {requestedPortalInfo?.name || ''} portal.
          </p>

          {/* User info */}
          <div className="bg-[var(--bg-elevated)] rounded-xl p-4 mb-6 border border-[var(--border-subtle)]">
            <div className="flex items-center gap-3">
              <Shield size={18} className="text-[var(--accent)]" />
              <div>
                <p className="text-xs text-[var(--text-muted)]">Your account type</p>
                <p className="text-[var(--text-primary)] font-medium">
                  {getRoleDisplayName(userRole)}
                </p>
              </div>
            </div>
          </div>

          {/* Available portals */}
          {accessiblePortals.length > 0 ? (
            <div>
              <p className="text-sm text-[var(--text-muted)] mb-4 text-center">
                You can access these portals:
              </p>

              <div className="grid gap-4">
                {accessiblePortals.map(portal => (
                  <AccessiblePortalCard
                    key={portal}
                    portal={portal}
                    onSelect={() => handleSelectPortal(portal)}
                  />
                ))}
              </div>
            </div>
          ) : (
            <p className="text-[var(--text-muted)] text-center">
              Please contact your administrator if you believe this is an error.
            </p>
          )}
        </motion.div>

        {/* Help text */}
        <p className="text-center text-xs text-[var(--text-muted)] mt-8">
          Need help? Contact your estate administrator.
        </p>
      </main>
    </div>
  );
}
