'use client';

import React, { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { AlertTriangle, Home, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

interface ErrorPageProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function ErrorPage({ error, reset }: ErrorPageProps) {
  const router = useRouter();

  useEffect(() => {
    console.error('[500 Error]', error);
  }, [error]);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[var(--bg-base)] p-4">
      <Card className="max-w-lg w-full bg-[var(--bg-card)] border-[var(--border-subtle)]">
        <CardContent className="p-8 text-center">
          {/* Icon */}
          <div className="flex justify-center mb-6">
            <div
              className="w-20 h-20 rounded-2xl flex items-center justify-center"
              style={{ backgroundColor: 'var(--danger)/20' }}
            >
              <AlertTriangle size={40} style={{ color: 'var(--danger)' }} />
            </div>
          </div>

          {/* Error code */}
          <p className="text-xs font-semibold tracking-widest uppercase text-[var(--danger)] mb-2">
            Error 500
          </p>

          {/* Heading */}
          <h1 className="text-2xl font-bold text-[var(--text-primary)] mb-3">
            Something went wrong
          </h1>

          {/* Description */}
          <p className="text-[var(--text-secondary)] mb-2 leading-relaxed">
            An unexpected error occurred on our end. Our team has been notified and is working to
            fix it.
          </p>

          {/* Error digest */}
          {error?.digest && (
            <p className="text-xs text-[var(--text-muted)] font-mono mb-6 bg-[var(--bg-surface)] px-3 py-1.5 rounded-lg inline-block">
              Reference: {error.digest}
            </p>
          )}

          {/* Actions */}
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <Button onClick={reset} className="gap-2">
              <RefreshCw size={16} />
              Try Again
            </Button>

            <Button
              onClick={() => router.push('/member-portal')}
              variant="outline"
              className="gap-2"
            >
              <Home size={16} />
              Go to Dashboard
            </Button>
          </div>

          {/* Support hint */}
          <p className="mt-8 text-xs text-[var(--text-muted)]">
            If this problem persists, please contact your system administrator.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
