/**
 * Portal Context — Manages portal selection state
 *
 * Portal selection is a navigation intent only — never an authorization claim.
 * The backend remains the final authority for permissions.
 */
'use client';

import React, { createContext, useContext, useState, useCallback, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';

export type PortalId = 'administration' | 'resident' | 'board';

export interface PortalInfo {
  id: PortalId;
  name: string;
  tagline: string;
  description: string;
  forWho: string;
  icon: React.ReactNode;
  route: string;
}

export const PORTALS: Record<PortalId, PortalInfo> = {
  administration: {
    id: 'administration',
    name: 'Administration',
    tagline: 'Estate Operations',
    description:
      'Manage estate operations, residents, finances, payments, reports and system administration.',
    forWho: 'For estate administrators',
    icon: <AdministrationIcon />,
    route: '/estate-manager-dashboard',
  },
  resident: {
    id: 'resident',
    name: 'Resident',
    tagline: 'Property Access',
    description:
      'View your property, account, payments, statements, notices and estate information.',
    forWho: 'For residents and property users',
    icon: <ResidentIcon />,
    route: '/member-portal',
  },
  board: {
    id: 'board',
    name: 'Board Member',
    tagline: 'Governance',
    description:
      'Review estate performance, financial information, reports and governance matters.',
    forWho: 'For board members',
    icon: <BoardIcon />,
    route: '/board-portal',
  },
};

// SVG Icons as components
function AdministrationIcon() {
  return (
    <svg
      width="32"
      height="32"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M9 3v18" />
      <path d="M3 9h18" />
      <path d="M9 9h.01" />
      <path d="M15 9h.01" />
      <path d="M9 15h.01" />
      <path d="M15 15h.01" />
    </svg>
  );
}

function ResidentIcon() {
  return (
    <svg
      width="32"
      height="32"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      <path d="M9 22V12h6v10" />
    </svg>
  );
}

function BoardIcon() {
  return (
    <svg
      width="32"
      height="32"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M3 9h18" />
      <path d="M9 21V9" />
      <circle cx="12" cy="12" r="1.5" />
      <circle cx="6" cy="6" r="1" />
      <circle cx="18" cy="6" r="1" />
    </svg>
  );
}

interface PortalContextType {
  selectedPortal: PortalId | null;
  setSelectedPortal: (portal: PortalId) => void;
  clearSelection: () => void;
  getPortalInfo: (id: PortalId) => PortalInfo;
}

const PortalContext = createContext<PortalContextType | undefined>(undefined);

export function PortalProvider({ children }: { children: React.ReactNode }) {
  const [selectedPortal, setSelectedPortalState] = useState<PortalId | null>(null);
  const router = useRouter();
  const searchParams = useSearchParams();

  // Initialize from URL query parameter
  useEffect(() => {
    const portalParam = searchParams.get('portal');
    if (portalParam && portalParam in PORTALS) {
      setSelectedPortalState(portalParam as PortalId);
    }
  }, [searchParams]);

  const setSelectedPortal = useCallback((portal: PortalId) => {
    setSelectedPortalState(portal);
    // Update URL without triggering navigation
    const url = new URL(window.location.href);
    url.searchParams.set('portal', portal);
    window.history.pushState({}, '', url.toString());
  }, []);

  const clearSelection = useCallback(() => {
    setSelectedPortalState(null);
    const url = new URL(window.location.href);
    url.searchParams.delete('portal');
    window.history.pushState({}, '', url.toString());
  }, []);

  const getPortalInfo = useCallback((id: PortalId) => PORTALS[id], []);

  return (
    <PortalContext.Provider
      value={{ selectedPortal, setSelectedPortal, clearSelection, getPortalInfo }}
    >
      {children}
    </PortalContext.Provider>
  );
}

export function usePortal() {
  const context = useContext(PortalContext);
  if (!context) {
    throw new Error('usePortal must be used within a PortalProvider');
  }
  return context;
}

/**
 * Get default portal for a role based on backend roles
 * This is a hint only — actual routing depends on user's permissions
 */
export function getDefaultPortalForRole(roles: string[]): PortalId | null {
  if (roles.includes('superadmin') || roles.includes('admin') || roles.includes('finance')) {
    return 'administration';
  }
  if (roles.includes('board')) {
    return 'board';
  }
  if (roles.includes('member') || roles.includes('security')) {
    return 'resident';
  }
  return 'resident'; // Default fallback
}
