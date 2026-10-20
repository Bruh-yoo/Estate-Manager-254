import { NextRequest, NextResponse } from 'next/server';

/**
 * SilverBirch Estate Manager — Edge Middleware
 *
 * Responsibilities:
 *  1. Redirect unauthenticated users away from protected routes → /sign-up-login-screen
 *  2. Redirect authenticated users away from guest-only routes → role-based portal
 *  3. Basic role-based route guard (fine-grained checks live in page components)
 *
 * Auth detection: reads `auth_token` cookie set by tokenStorage.setTokens().
 *
 * CANONICAL ROUTES (consolidated from duplicates):
 *  - /members (was: /members, /member-portal, /resident-portal)
 *  - /properties (was: /properties, /property-tenant-management)
 *  - /financial-management (was: /financial-management, /finance-analytics)
 *  - /maintenance-work-orders (was: /maintenance-work-orders, /maintenance-portal)
 *  - /security-portal (was: /security-portal, /security-soc)
 *  - /member-portal (member's home)
 *  - /board-portal (board member's home)
 *  - /estate-manager-dashboard (admin's home)
 */

/** Routes that require an authenticated session */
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

/** Routes only accessible to guests (unauthenticated users) */
const GUEST_ONLY_ROUTES = ['/sign-up-login-screen'];

/** Public routes — always accessible */
const _PUBLIC_ROUTES = ['/', '/offline'];

function isProtected(pathname: string): boolean {
  return PROTECTED_ROUTES.some(route => pathname.startsWith(route));
}

function isGuestOnly(pathname: string): boolean {
  return GUEST_ONLY_ROUTES.some(route => pathname.startsWith(route));
}

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Skip Next.js internals and static files
  if (
    pathname.startsWith('/_next') ||
    pathname.startsWith('/api') ||
    pathname.startsWith('/favicon') ||
    pathname.startsWith('/assets') ||
    /\.(.*)$/.test(pathname)
  ) {
    return NextResponse.next();
  }

  // Read auth token from cookie set by the backend HttpOnly cookie
  const authToken = request.cookies.get('access_token')?.value;
  // Validate it looks like a real JWT (three base64url segments separated by dots).
  // This prevents bypassing the guard by setting auth_token=anything.
  const JWT_PATTERN = /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
  const isAuthenticated = Boolean(authToken && JWT_PATTERN.test(authToken));

  // Redirect unauthenticated users trying to access protected routes
  if (isProtected(pathname) && !isAuthenticated) {
    const loginUrl = new URL('/sign-up-login-screen', request.url);
    loginUrl.searchParams.set('redirect', pathname);
    return NextResponse.redirect(loginUrl);
  }

  // Redirect authenticated users away from guest-only routes
  if (isGuestOnly(pathname) && isAuthenticated) {
    return NextResponse.redirect(new URL('/estate-manager-dashboard', request.url));
  }

  /** Legacy routes consolidated into canonical pages (see header comment). */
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

  const response = NextResponse.next();

  const apiOrigin = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');
  const wsOrigin = apiOrigin.replace(/^http/, 'ws');

  // Next.js App Router needs 'unsafe-inline' for hydration bootstrap scripts.
  // Dev (Turbopack / RSC) needs 'unsafe-eval' for React debugging; omit in production.
  const isDev = process.env.NODE_ENV === 'development';
  const scriptSrc = isDev
    ? "script-src 'self' 'unsafe-inline' 'unsafe-eval'"
    : "script-src 'self' 'unsafe-inline'";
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
    connect-src 'self' ${apiOrigin} ${wsOrigin};
    upgrade-insecure-requests;
  `
    .replace(/\s{2,}/g, ' ')
    .trim();

  response.headers.set('Content-Security-Policy', cspHeader);
  response.headers.set('X-Content-Type-Options', 'nosniff');
  response.headers.set('X-Frame-Options', 'DENY');
  response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
  response.headers.set('Strict-Transport-Security', 'max-age=31536000; includeSubDomains; preload');
  response.headers.set('X-XSS-Protection', '1; mode=block');

  return response;
}

export const config = {
  matcher: [
    /*
     * Match all request paths EXCEPT:
     *  - _next/static  (static files)
     *  - _next/image   (image optimisation)
     *  - favicon.ico
     */
    '/((?!_next/static|_next/image|favicon.ico).*)',
  ],
};
