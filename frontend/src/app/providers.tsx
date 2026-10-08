'use client';

import React, { ReactNode, useEffect } from 'react';
import { QueryProvider } from '@/components/QueryProvider';
import ErrorBoundary from '@/components/ErrorBoundary';
import { useAuthStore } from '@/store/authStore';
import { PortalProvider } from '@/context/PortalContext';

/**
 * Root Providers — wraps the entire app with necessary client-side providers.
 * - ErrorBoundary: catches component render errors
 * - QueryProvider: TanStack React Query for server state
 * - Auth init: re-hydrates user session from storage on app load
 * - PortalProvider: provides portal selection context for the whole app
 */
export function Providers({ children }: { children: ReactNode }) {
  useEffect(() => {
    // Re-hydrate auth session (user + isAuthenticated) from the persisted
    // zustand slice on app mount. Tokens stay in backend HttpOnly cookies.
    useAuthStore.getState().initFromStorage();
  }, []);

  return (
    <ErrorBoundary>
      <QueryProvider>
        <PortalProvider>{children}</PortalProvider>
      </QueryProvider>
    </ErrorBoundary>
  );
}
