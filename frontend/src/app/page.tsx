'use client';
import RouteRedirect from '@/components/RouteRedirect';

export default function Home() {
  // Root route forwards into the application. Middleware governs the flow:
  // unauthenticated users land on /sign-up-login-screen (guest-only),
  // authenticated users are bounced by middleware to their role portal.
  return <RouteRedirect to="/sign-up-login-screen" />;
}
