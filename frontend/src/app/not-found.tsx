'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { Home, ArrowLeft } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

export default function NotFound() {
  const router = useRouter();

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[var(--bg-base)] p-4">
      <Card className="max-w-lg w-full bg-[var(--bg-card)] border-[var(--border-subtle)]">
        <CardContent className="p-8 text-center">
          {/* Icon */}
          <div className="flex justify-center mb-6">
            <div
              className="w-20 h-20 rounded-2xl flex items-center justify-center"
              style={{ backgroundColor: 'var(--accent-soft)' }}
            >
              <span className="text-4xl font-bold text-[var(--accent)]">404</span>
            </div>
          </div>

          {/* Heading */}
          <h1 className="text-2xl font-bold text-[var(--text-primary)] mb-3">Page not found</h1>

          {/* Description */}
          <p className="text-[var(--text-secondary)] mb-8 leading-relaxed">
            The page you&apos;re looking for doesn&apos;t exist or has been moved. Check the URL or
            navigate back to the dashboard.
          </p>

          {/* Actions */}
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <Button onClick={() => router?.back()} variant="outline" className="gap-2">
              <ArrowLeft size={16} />
              Go Back
            </Button>

            <Button onClick={() => router?.push('/member-portal')} className="gap-2">
              <Home size={16} />
              Go to Dashboard
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
