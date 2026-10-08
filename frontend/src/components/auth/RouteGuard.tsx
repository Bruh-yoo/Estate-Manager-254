/**
 * RouteGuard — Protects routes based on user roles
 *
 * This is a frontend UX guard only. Backend enforces all authorization.
 * Even if this component is bypassed, the backend will reject unauthorized requests.
 */
'use client';

import React, { useEffect, useState } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { useAuthStore } from '@/store/authStore';
import { PortalId, PORTALS } from '@/context/PortalContext';
import type { SilverBirchRole } from '@/types';
import { Skeleton } from '@/components/ui/skeleton';
import Link from 'next/link';

// Role → Required Portal Mapping
// A user needs access to the specific portal for the route
const PORTAL_FOR_ROUTE: Record<string, PortalId> = {
  // Administration routes
  '/estate-manager-dashboard': 'administration',
  '/administration': 'administration',
  '/financial-management': 'administration',
  '/members': 'administration',
  '/reports': 'administration',
  '/governance': 'administration',
  '/excel-import': 'administration',
  '/ai-center': 'administration',

  // Board routes
  '/board-portal': 'board',
  '/security-portal': 'board',

  // Resident routes
  '/member-portal': 'resident',
  '/tenant-dashboard': 'resident',
  '/contributions': 'resident',
  '/maintenance-work-orders': 'resident',
  '/visitor-registration': 'resident',
  '/communications': 'resident',
  '/profile': 'resident',
  '/properties': 'resident',
};

// Default portal per role (fallback when route not explicitly mapped)
const DEFAULT_PORTAL_FOR_ROLE: Record<SilverBirchRole, PortalId> = {
  superadmin: 'administration',
  admin: 'administration',
  finance: 'administration',
  board: 'board',
  security: 'resident',
  member: 'resident',
};

/**
 * Check if a role has access to a portal
 * This is a frontend hint only — backend enforces authorization
 */
function roleHasPortalAccess(role: SilverBirchRole, portalId: PortalId): boolean {
  switch (portalId) {
    case 'administration':
      return ['superadmin', 'admin', 'finance'].includes(role);
    case 'board':
      return role === 'board';
    case 'resident':
      return ['member', 'security'].includes(role);
    default:
      return false;
  }
}

/**
 * Get the required portal for a given route path
 */
function getRequiredPortal(pathname: string): PortalId | null {
  // Check exact matches first
  if (PORTAL_FOR_ROUTE[pathname]) {
    return PORTAL_FOR_ROUTE[pathname];
  }

  // Check if any prefix matches (e.g., /admin/*)
  for (const [prefix, portal] of Object.entries(PORTAL_FOR_ROUTE)) {
    if (pathname.startsWith(prefix) && prefix !== pathname) {
      return portal;
    }
  }

  return null;
}

interface RouteGuardProps {
  children: React.ReactNode;
  /** Optional: specific roles that are allowed (if not set, uses route-based portal mapping) */
  allowedRoles?: SilverBirchRole[];
  /** Optional: specific portal that is required */
  requiredPortal?: PortalId;
  /** Optional: redirect to this portal if user lacks access (instead of showing access denied) */
  redirectToPortal?: PortalId;
  /** Show loading state while checking auth */
  showLoading?: boolean;
}

/**
 * RouteGuard Component
 *
 * Protects routes by checking if the authenticated user has the required role/portal.
 *
 * Security Note: This is a frontend UX guard only. The backend MUST enforce all
 * authorization decisions. A malicious user can bypass this component by directly
 * calling API endpoints or modifying localStorage.
 */
export function RouteGuard({
  children,
  allowedRoles,
  requiredPortal,
  redirectToPortal,
  showLoading = true,
}: RouteGuardProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { isAuthenticated, user, isLoading } = useAuthStore();
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    // Skip if still loading
    if (isLoading) {
      return;
    }

    // Check authentication
    if (!isAuthenticated) {
      // Not authenticated - redirect to landing page with intended portal
      const required = requiredPortal || getRequiredPortal(pathname);
      const redirectUrl = required ? `/?portal=${required}` : '/';
      router.replace(redirectUrl);
      return;
    }

    // Check role/portal access
    if (user?.role) {
      const userRole = user.role as SilverBirchRole;

      // If specific roles are allowed, check them
      if (allowedRoles && !allowedRoles.includes(userRole)) {
        // User role not in allowed list
        handleAccessDenied(userRole);
        return;
      }

      // If a specific portal is required, check access
      const portalToCheck = requiredPortal || getRequiredPortal(pathname);
      if (portalToCheck && !roleHasPortalAccess(userRole, portalToCheck)) {
        // User doesn't have access to the required portal
        handleAccessDenied(userRole);
        return;
      }
    }

    // Access granted
    setChecked(true);
  }, [isAuthenticated, isLoading, user, pathname, requiredPortal, allowedRoles]);

  const handleAccessDenied = (userRole: SilverBirchRole) => {
    // If redirectToPortal is set, redirect there
    if (redirectToPortal) {
      router.replace(PORTALS[redirectToPortal].route);
      return;
    }

    // Otherwise show access denied
    router.replace('/unauthorized');
  };

  // Show loading state
  if (showLoading && isLoading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base)] p-6">
        <div className="max-w-4xl mx-auto space-y-4">
          <Skeleton className="h-8 w-48 bg-[var(--bg-card)]" />
          <Skeleton className="h-64 w-full bg-[var(--bg-card)]" />
          <div className="grid grid-cols-3 gap-4">
            <Skeleton className="h-32 bg-[var(--bg-card)]" />
            <Skeleton className="h-32 bg-[var(--bg-card)]" />
            <Skeleton className="h-32 bg-[var(--bg-card)]" />
          </div>
        </div>
      </div>
    );
  }

  // If access check failed, don't render children
  if (!checked) {
    return null;
  }

  return <>{children}</>;
}

/**
 * Higher-order component wrapper for protecting pages
 */
export function withRouteGuard<P extends object>(
  Component: React.ComponentType<P>,
  options: RouteGuardProps
) {
  return function GuardedComponent(props: P) {
    return (
      <RouteGuard {...options}>
        <Component {...props} />
      </RouteGuard>
    );
  };
}

export default RouteGuard;
