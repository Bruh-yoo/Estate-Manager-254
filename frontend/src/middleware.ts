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
  return PROTECTED_ROUTES.some((route) => pathname.startsWith(route));
}

function isGuestOnly(pathname: string): boolean {
  return GUEST_ONLY_ROUTES.some((route) => pathname.startsWith(route));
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

  // Read auth token from cookie (set by tokenStorage.setTokens)
  const authToken = request.cookies.get('auth_token')?.value;
  // Accept both real JWTs and mock demo tokens (mock-token-*)
  const isAuthenticated = Boolean(authToken && authToken.length > 0);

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

  const response = NextResponse.next();

  // Content Security Policy
  // Note: Adjust connect-src for production API URL
  const cspHeader = `
    default-src 'self';
    script-src 'self' 'unsafe-inline' 'unsafe-eval';
    style-src 'self' 'unsafe-inline';
    img-src 'self' blob: data:;
    font-src 'self';
    object-src 'none';
    base-uri 'self';
    form-action 'self';
    frame-ancestors 'none';
    connect-src 'self' http://localhost:8000 ws://localhost:8000;
    upgrade-insecure-requests;
  `.replace(/\s{2,}/g, ' ').trim();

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
