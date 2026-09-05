'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Icon from '@/components/ui/AppIcon';

export default function OfflinePage() {
  const router = useRouter();
  const [isRetrying, setIsRetrying] = useState(false);
  const [isOnline, setIsOnline] = useState(false);

  useEffect(() => {
    // Check initial online status
    setIsOnline(navigator.onLine);

    const handleOnline = () => {
      setIsOnline(true);
      // Auto-redirect when connection is restored
      setTimeout(() => router?.push('/estate-manager-dashboard'), 800);
    };

    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [router]);

  const handleRetry = async () => {
    setIsRetrying(true);
    // Small delay to show the spinner
    await new Promise(resolve => setTimeout(resolve, 1200));

    if (navigator.onLine) {
      router?.push('/estate-manager-dashboard');
    } else {
      setIsRetrying(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-background p-4">
      <div className="text-center max-w-lg">
        {/* Icon */}
        <div className="flex justify-center mb-6">
          <div className="w-20 h-20 rounded-2xl bg-warning/10 flex items-center justify-center">
            <Icon name="WifiIcon" size={40} className="text-warning" />
          </div>
        </div>

        {/* Status indicator */}
        <div className="flex items-center justify-center gap-2 mb-2">
          <span
            className={`w-2 h-2 rounded-full ${isOnline ? 'bg-success animate-pulse' : 'bg-danger'}`}
          />
          <p className="text-sm font-semibold tracking-widest uppercase text-warning">
            {isOnline ? 'Connection restored' : 'No connection'}
          </p>
        </div>

        {/* Heading */}
        <h1 className="text-2xl font-bold text-foreground mb-3">
          {isOnline ? 'Back online!' : "You're offline"}
        </h1>

        {/* Description */}
        <p className="text-muted-foreground mb-8 leading-relaxed">
          {isOnline
            ? 'Your connection has been restored. Redirecting you to the dashboard…'
            : 'EstateManager requires an internet connection. Check your network settings and try again.'}
        </p>

        {/* Retry tips */}
        {!isOnline && (
          <ul className="text-left text-sm text-muted-foreground bg-muted rounded-xl p-4 mb-8 space-y-2">
            <li className="flex items-start gap-2">
              <Icon
                name="CheckCircleIcon"
                size={16}
                className="text-muted-foreground mt-0.5 shrink-0"
              />
              Check your Wi-Fi or mobile data connection
            </li>
            <li className="flex items-start gap-2">
              <Icon
                name="CheckCircleIcon"
                size={16}
                className="text-muted-foreground mt-0.5 shrink-0"
              />
              Try disabling and re-enabling your network adapter
            </li>
            <li className="flex items-start gap-2">
              <Icon
                name="CheckCircleIcon"
                size={16}
                className="text-muted-foreground mt-0.5 shrink-0"
              />
              Move closer to your router if using Wi-Fi
            </li>
          </ul>
        )}

        {/* Actions */}
        {!isOnline && (
          <button
            onClick={handleRetry}
            disabled={isRetrying}
            className="btn-primary disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isRetrying ? (
              <>
                <Icon name="ArrowPathIcon" size={16} className="animate-spin" />
                Checking connection…
              </>
            ) : (
              <>
                <Icon name="ArrowPathIcon" size={16} />
                Retry Connection
              </>
            )}
          </button>
        )}
      </div>
    </div>
  );
}
