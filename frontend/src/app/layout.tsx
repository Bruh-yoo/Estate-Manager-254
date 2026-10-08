import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import React, { Suspense } from 'react';
import { Providers } from './providers';
import './globals.css';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'Estate Manager',
  description: 'Enterprise estate management platform for Kenyan gated communities',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <Suspense fallback={<div />}>
          {/* required for useSearchParams client hooks */}
          <Providers>{children}</Providers>
        </Suspense>
      </body>
    </html>
  );
}
