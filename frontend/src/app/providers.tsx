'use client';

import React, { ReactNode, useEffect } from 'react';
import { QueryProvider } from '@/components/QueryProvider';
import ErrorBoundary from '@/components/ErrorBoundary';
import { useAuthStore } from '@/store/authStore';

/**
 * Root Providers — wraps the entire app with necessary client-side providers.
 * - ErrorBoundary: catches component render errors
 * - QueryProvider: TanStack React Query for server state
 * - Auth init: re-hydrates user session from storage on app load
 */
export function Providers({ children }: { children: ReactNode }) {
  useEffect(() => {
    // Re-hydrate auth state from sessionStorage on app mount
    useAuthStore.getState().initFromStorage();
  }, []);

  return (
    <ErrorBoundary>
      <QueryProvider>{children}</QueryProvider>
    </ErrorBoundary>
  );
}
