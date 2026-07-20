/**
 * SilverBirch Estate Manager — React Query Provider
 * Wraps the app with TanStack React Query client for server-state management.
 */
'use client';

import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Create a stable QueryClient instance with sensible defaults
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Data is considered fresh for 30 seconds
      staleTime: 30_000,
      // Retry failed requests once before showing error
      retry: 1,
      // ✅ FIXED: Refetch only on window focus in development
      refetchOnWindowFocus: process.env.NODE_ENV === 'development',
    },
  },
});

export function QueryProvider({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
}
