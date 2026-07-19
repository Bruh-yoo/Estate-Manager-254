'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import Icon from '@/components/ui/AppIcon';

export default function NotFound() {
  const router = useRouter();

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-background p-4">
      <div className="text-center max-w-lg">
        {/* Icon */}
        <div className="flex justify-center mb-6">
          <div className="w-20 h-20 rounded-2xl bg-secondary flex items-center justify-center">
            <Icon name="MagnifyingGlassIcon" size={40} className="text-primary" />
          </div>
        </div>

        {/* Error code */}
        <p className="text-sm font-semibold tracking-widest uppercase text-primary mb-2">
          Error 404
        </p>

        {/* Heading */}
        <h1 className="text-2xl font-bold text-foreground mb-3">
          Page not found
        </h1>

        {/* Description */}
        <p className="text-muted-foreground mb-8 leading-relaxed">
          The page you're looking for doesn't exist or has been moved. Check the URL or navigate back to the dashboard.
        </p>

        {/* Actions */}
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <button
            onClick={() => router?.back()}
            className="btn-primary"
          >
            <Icon name="ArrowLeftIcon" size={16} />
            Go Back
          </button>

          <button
            onClick={() => router?.push('/estate-manager-dashboard')}
            className="btn-secondary"
          >
            <Icon name="HomeIcon" size={16} />
            Go to Dashboard
          </button>
        </div>
      </div>
    </div>
  );
}