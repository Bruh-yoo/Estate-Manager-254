/**
 * RouteRedirect — Client-side redirect component for consolidated routes.
 * Renders a simple loading state while redirecting.
 */
'use client';
import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

interface RouteRedirectProps {
  to: string;
}

export default function RouteRedirect({ to }: RouteRedirectProps) {
  const router = useRouter();

  useEffect(() => {
    router.replace(to);
  }, [router, to]);

  return (
    <div className="flex items-center justify-center min-h-screen bg-background">
      <div className="text-center">
        <div className="w-8 h-8 border-2 border-accent border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-sm text-muted-foreground">Redirecting…</p>
      </div>
    </div>
  );
}
