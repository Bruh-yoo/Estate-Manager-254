import { NextRequest, NextResponse } from 'next/server';
import {
  ROLE_HOME,
  canAccessPath,
  pickPrimaryRole,
  rolesFromAccessToken,
  type SilverBirchRole,
} from '@/lib/rbac';

/**
 * Edge middleware — session cookie check + role route matrix.
 * Fine-grained permission checks remain on the API (DB-backed).
 */

const PROTECTED_ROUTES = [
  '/estate-manager-dashboard',
  '/properties',
  '/members',
  '/financial-management',
  '/maintenance-work-orders',
  '/member-portal',
  '/board-portal',
  '/security-portal',
  '/communications',
  '/governance',
  '/reports',
  '/ai-center',
  '/excel-import',
  '/administration',
  '/profile',
  '/tenant-dashboard',
  '/visitor-registration',
  '/contributions',
];

const GUEST_ONLY_ROUTES = ['/sign-up-login-screen'];

function isProtected(pathname: string): boolean {
  return PROTECTED_ROUTES.some(route => pathname.startsWith(route));
}

function isGuestOnly(pathname: string): boolean {
  return GUEST_ONLY_ROUTES.some(route => pathname.startsWith(route));
}

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  if (
    pathname.startsWith('/_next') ||
    pathname.startsWith('/api') ||
    pathname.startsWith('/favicon') ||
    pathname.startsWith('/assets') ||
    /\.(.*)$/.test(pathname)
  ) {
    return NextResponse.next();
  }

  const authToken = request.cookies.get('access_token')?.value;
  const JWT_PATTERN = /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
  const isTokenUnexpired = (token: string): boolean => {
    try {
      const payloadSegment = token.split('.')[1];
      const base64 = payloadSegment.replace(/-/g, '+').replace(/_/g, '/');
      const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=');
      const claims = JSON.parse(atob(padded)) as { exp?: unknown };
      if (typeof claims.exp === 'number' && claims.exp * 1000 <= Date.now()) {
        return false;
      }
      return true;
    } catch {
      return false;
    }
  };
  const isAuthenticated = Boolean(
    authToken && JWT_PATTERN.test(authToken) && isTokenUnexpired(authToken)
  );
  const role: SilverBirchRole = isAuthenticated
    ? pickPrimaryRole(rolesFromAccessToken(authToken!))
    : 'member';

  if (isProtected(pathname) && !isAuthenticated) {
    const loginUrl = new URL('/sign-up-login-screen', request.url);
    loginUrl.searchParams.set('redirect', pathname);
    return NextResponse.redirect(loginUrl);
  }

  if (isGuestOnly(pathname) && isAuthenticated) {
    return NextResponse.redirect(new URL(ROLE_HOME[role], request.url));
  }

  if (isAuthenticated && isProtected(pathname) && !canAccessPath(pathname, role)) {
    return NextResponse.redirect(new URL(ROLE_HOME[role], request.url));
  }

  const LEGACY_REDIRECTS: Record<string, string> = {
    '/finance-analytics': '/financial-management',
    '/security-soc': '/security-portal',
  };
  for (const [legacy, canonical] of Object.entries(LEGACY_REDIRECTS)) {
    if (pathname === legacy || pathname.startsWith(`${legacy}/`)) {
      const url = new URL(canonical, request.url);
      url.search = request.nextUrl.search;
      return NextResponse.redirect(url);
    }
  }

  const nonce = btoa(crypto.randomUUID());
  const isDev = process.env.NODE_ENV === 'development';
  const forwardedProto = request.headers.get('x-forwarded-proto')?.split(',')[0]?.trim();
  const isHttps = request.nextUrl.protocol === 'https:' || forwardedProto === 'https';
  const scriptSrc = isDev
    ? "script-src 'self' 'unsafe-inline' 'unsafe-eval'"
    : `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'`;
  const connectSrc = isDev
    ? "connect-src 'self' http://127.0.0.1:8000 http://localhost:8000 ws://127.0.0.1:8000 ws://localhost:8000"
    : "connect-src 'self'";
  const cspHeader = `
    default-src 'self';
    ${scriptSrc};
    style-src 'self' 'unsafe-inline';
    img-src 'self' blob: data:;
    font-src 'self';
    object-src 'none';
    base-uri 'self';
    form-action 'self';
    frame-ancestors 'none';
    ${connectSrc};
    ${isHttps && !isDev ? 'upgrade-insecure-requests;' : ''}
  `
    .replace(/\s{2,}/g, ' ')
    .trim();

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set('x-nonce', nonce);
  requestHeaders.set('Content-Security-Policy', cspHeader);

  const response = NextResponse.next({
    request: {
      headers: requestHeaders,
    },
  });

  response.headers.set('Content-Security-Policy', cspHeader);
  response.headers.set('X-Content-Type-Options', 'nosniff');
  response.headers.set('X-Frame-Options', 'DENY');
  response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
  if (isHttps && !isDev) {
    response.headers.set(
      'Strict-Transport-Security',
      'max-age=31536000; includeSubDomains; preload'
    );
  }
  response.headers.set('X-XSS-Protection', '1; mode=block');
  response.headers.set(
    'Permissions-Policy',
    'camera=(), microphone=(), geolocation=(), interest-cohort=()'
  );

  return response;
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
};
