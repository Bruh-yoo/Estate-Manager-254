/**
 * @jest-environment node
 */

jest.mock('next/server', () => ({
  NextResponse: {
    next: jest.fn((init?: { request?: { headers?: Headers } }) => {
      const headers = new Headers();
      return { headers, requestHeaders: init?.request?.headers };
    }),
    redirect: jest.fn((url: URL) => ({ redirectedTo: url.toString(), headers: new Headers() })),
  },
}));

import { middleware } from '@/middleware';
import { isSafeUrl, sanitizeHtml } from '@/lib/security';

describe('SSR HTML sanitization & URL safety', () => {
  it('strips script/svg/iframe tags when window is undefined (SSR)', () => {
    const dirty = '<p>Hello</p><script>alert(1)</script><svg onload="x">bad</svg>';
    const clean = sanitizeHtml(dirty);
    expect(clean).toBe('Hello');
    expect(clean).not.toContain('<script');
    expect(clean).not.toContain('<svg');
  });

  it('rejects protocol-relative and javascript URLs', () => {
    expect(isSafeUrl('/dashboard')).toBe(true);
    expect(isSafeUrl('//evil.example.com/phish')).toBe(false);
    expect(isSafeUrl('javascript:alert(1)')).toBe(false);
    expect(isSafeUrl('https://estatemanager.co.ke/receipts')).toBe(true);
    expect(isSafeUrl('https://attacker.example.com/x')).toBe(false);
  });
});

describe('CSP nonce middleware in production', () => {
  const originalEnv = process.env.NODE_ENV;

  afterEach(() => {
    (process.env as Record<string, string | undefined>).NODE_ENV = originalEnv;
  });

  it('sets per-request nonce in script-src without unsafe-inline in production', () => {
    (process.env as Record<string, string | undefined>).NODE_ENV = 'production';
    const mockRequest = {
      nextUrl: { pathname: '/', search: '', protocol: 'https:' },
      url: 'https://app.estatemanager.co.ke/',
      headers: new Headers(),
      cookies: { get: () => undefined },
    } as unknown as Parameters<typeof middleware>[0];

    const res = middleware(mockRequest) as unknown as {
      headers: Headers;
      requestHeaders?: Headers;
    };

    const csp = res.headers.get('Content-Security-Policy') || '';
    const nonce = res.requestHeaders?.get('x-nonce');
    expect(nonce).toBeTruthy();
    expect(csp).toContain(`script-src 'self' 'nonce-${nonce}' 'strict-dynamic'`);
    expect(csp).not.toMatch(/script-src[^;]*'unsafe-inline'/);
    expect(csp).toContain('upgrade-insecure-requests');
    expect(res.headers.get('Strict-Transport-Security')).toContain('max-age=31536000');
  });

  it('does not upgrade HTTP requests to HTTPS or emit HSTS', () => {
    (process.env as Record<string, string | undefined>).NODE_ENV = 'production';
    const mockRequest = {
      nextUrl: { pathname: '/', search: '', protocol: 'http:' },
      url: 'http://localhost:4028/',
      headers: new Headers(),
      cookies: { get: () => undefined },
    } as unknown as Parameters<typeof middleware>[0];

    const res = middleware(mockRequest) as unknown as { headers: Headers };
    const csp = res.headers.get('Content-Security-Policy') || '';
    expect(csp).not.toContain('upgrade-insecure-requests');
    expect(res.headers.get('Strict-Transport-Security')).toBeNull();
  });

  it('enables HTTPS directives when a trusted proxy marks the request HTTPS', () => {
    (process.env as Record<string, string | undefined>).NODE_ENV = 'production';
    const headers = new Headers({ 'x-forwarded-proto': 'https' });
    const mockRequest = {
      nextUrl: { pathname: '/', search: '', protocol: 'http:' },
      url: 'http://app.estatemanager.co.ke/',
      headers,
      cookies: { get: () => undefined },
    } as unknown as Parameters<typeof middleware>[0];

    const res = middleware(mockRequest) as unknown as { headers: Headers };
    const csp = res.headers.get('Content-Security-Policy') || '';
    expect(csp).toContain('upgrade-insecure-requests');
    expect(res.headers.get('Strict-Transport-Security')).toContain('max-age=31536000');
  });
});
