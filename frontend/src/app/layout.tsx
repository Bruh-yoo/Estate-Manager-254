import type { Metadata, Viewport } from 'next';
import { headers } from 'next/headers';
import { Providers } from './providers';
import PoweredByFooter from '@/components/layout/PoweredByFooter';
import '@/styles/index.css';
import './globals.css';

export const metadata: Metadata = {
  title: 'SilverBirch Estate Manager',
  description: 'SilverBirch Estate — levies, M-Pesa, security, and governance',
};

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // Read middleware-issued nonce so SSR renders dynamically per request with matching CSP.
  const requestHeaders = await headers();
  const nonce = requestHeaders.get('x-nonce') ?? undefined;

  return (
    <html lang="en" data-csp-nonce={nonce ? 'configured' : undefined}>
      <body className="font-sans antialiased min-h-dvh flex flex-col">
        <div className="flex-1 min-w-0">
          <Providers>{children}</Providers>
        </div>
        <PoweredByFooter root />
      </body>
    </html>
  );
}
