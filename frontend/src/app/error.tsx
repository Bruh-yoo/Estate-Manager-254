'use client';

import React, { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Icon from '@/components/ui/AppIcon';

interface ErrorPageProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function ErrorPage({ error, reset }: ErrorPageProps) {
  const router = useRouter();

  useEffect(() => {
    // Log the error to an error reporting service
    console.error('[500 Error]', error);
  }, [error]);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-background p-4">
      <div className="text-center max-w-lg">
        {/* Icon */}
        <div className="flex justify-center mb-6">
          <div className="w-20 h-20 rounded-2xl bg-danger/10 flex items-center justify-center">
            <Icon name="ExclamationTriangleIcon" size={40} className="text-danger" />
          </div>
        </div>

        {/* Error code */}
        <p className="text-sm font-semibold tracking-widest uppercase text-danger mb-2">
          Error 500
        </p>

        {/* Heading */}
        <h1 className="text-2xl font-bold text-foreground mb-3">
          Something went wrong
        </h1>

        {/* Description */}
        <p className="text-muted-foreground mb-2 leading-relaxed">
          An unexpected error occurred on our end. Our team has been notified and is working to fix it.
        </p>

        {/* Error digest for support reference */}
        {error?.digest && (
          <p className="text-xs text-muted-foreground/60 font-mono mb-6 bg-muted px-3 py-1.5 rounded-lg inline-block">
            Reference: {error.digest}
          </p>
        )}

        {!error?.digest && <div className="mb-6" />}

        {/* Actions */}
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <button
            onClick={reset}
            className="btn-primary"
          >
            <Icon name="ArrowPathIcon" size={16} />
            Try Again
          </button>

          <button
            onClick={() => router.push('/estate-manager-dashboard')}
            className="btn-secondary"
          >
            <Icon name="HomeIcon" size={16} />
            Go to Dashboard
          </button>
        </div>

        {/* Support hint */}
        <p className="mt-8 text-xs text-muted-foreground/60">
          If this problem persists, please contact your system administrator.
        </p>
      </div>
    </div>
  );
}
