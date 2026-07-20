'use client';

import Link from 'next/link';

export default function Unauthorized() {
  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-background p-6">
      <div className="max-w-md w-full text-center">
        <div className="w-16 h-16 rounded-2xl bg-danger/10 flex items-center justify-center mx-auto mb-5">
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 24 24"
            fill="currentColor"
            className="w-8 h-8 text-danger"
          >
            <path d="M3.98 8.223A10.477 10.477 0 001.934 12c2.292 5.118 7.16 8.75 12.066 8.75q.521 0 1.042-.052a11.36 11.36 0 01-7.066-3.6a11.385 11.385 0 01-2.948-7.524z" />
            <path d="M15.026 11.9a5 5 0 11-10 0 5 5 0 0110 0z" />
          </svg>
        </div>

        <p className="text-xs font-semibold tracking-widest uppercase text-danger mb-2">
          Access Denied
        </p>

        <h1 className="text-2xl font-bold text-foreground mb-2">
          Unauthorized
        </h1>

        <p className="text-sm text-muted-foreground mb-6">
          You don't have permission to access this resource. Please contact your administrator if you believe this is a mistake.
        </p>

        <Link
          href="/estate-manager-dashboard"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold bg-primary text-white hover:bg-primary/90 transition-colors"
        >
          Back to Dashboard
        </Link>
      </div>
    </div>
  );
}