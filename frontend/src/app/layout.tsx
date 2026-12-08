import type { Metadata } from 'next';
import { headers } from 'next/headers';
import { Providers } from './providers';
import '@/styles/index.css';
import './globals.css';

export const metadata: Metadata = {
  title: 'SilverBirch Estate Manager',
  description: 'SilverBirch Estate — levies, M-Pesa, security, and governance',
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // Read middleware-issued nonce so SSR renders dynamically per request with matching CSP.
  const requestHeaders = await headers();
  const nonce = requestHeaders.get('x-nonce') ?? undefined;

  return (
    <html lang="en" data-csp-nonce={nonce ? 'configured' : undefined}>
      <body className="font-sans antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
