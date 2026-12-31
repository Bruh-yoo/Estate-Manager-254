/**
 * Unit tests for the auth store, API client behaviour, and RouteRedirect.
 * Uses real modules with only the network boundary (authApi / fetch) mocked.
 */
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';

import { useAuthStore } from '@/store/authStore';
import { apiClient, ApiError } from '@/lib/api/client';
import RouteRedirect from '@/components/RouteRedirect';

// ─── Helpers ─────────────────────────────────────────────────────────────────

/** Build a syntactically valid (unsigned) JWT for jwt-decode. */
function makeJwt(claims: Record<string, unknown>): string {
  const encode = (obj: unknown) => Buffer.from(JSON.stringify(obj)).toString('base64url');
  return `${encode({ alg: 'HS256', typ: 'JWT' })}.${encode(claims)}.signature`;
}

const SUPERADMIN_JWT = makeJwt({
  sub: '11111111-1111-1111-1111-111111111111',
  email: 'admin@silverbirch.co.ke',
  first_name: 'Ada',
  last_name: 'Admin',
  role: 'superadmin',
  permissions: ['*:all'],
  exp: Math.floor(Date.now() / 1000) + 900,
  type: 'access',
});

const MEMBER_JWT = makeJwt({
  sub: '22222222-2222-2222-2222-222222222222',
  email: 'member@silverbirch.co.ke',
  first_name: 'Mem',
  last_name: 'Ber',
  role: 'member',
  permissions: ['profile:view'],
  exp: Math.floor(Date.now() / 1000) + 900,
  type: 'access',
});

const loginEnvelope = (access: string, refresh = access) => ({
  access_token: access,
  refresh_token: refresh,
  token_type: 'bearer' as const,
  expires_in: 900,
  mfa_required: false,
  mfa_enrollment_required: false,
});

// ─── Module mocks ────────────────────────────────────────────────────────────

const mockLogin = jest.fn();
const mockLogout = jest.fn();
const mockGetSession = jest.fn();
jest.mock('@/lib/api/auth', () => ({
  authApi: {
    login: (...args: unknown[]) => mockLogin(...args),
    logout: (...args: unknown[]) => mockLogout(...args),
    getSession: (...args: unknown[]) => mockGetSession(...args),
  },
}));

const mockReplace = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({ replace: mockReplace, push: jest.fn(), prefetch: jest.fn() }),
  usePathname: () => '/',
}));

// ─── Auth store ──────────────────────────────────────────────────────────────

describe('authStore', () => {
  beforeEach(() => {
    jest.resetAllMocks();
    mockLogin.mockReset();
    mockLogout.mockReset();
    mockReplace.mockReset();
    useAuthStore.setState({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: false,
      mfaRequired: false,
      mfaToken: null,
    });
  });

  it('login stores the decoded user and marks authenticated', async () => {
    mockLogin.mockResolvedValue(loginEnvelope(SUPERADMIN_JWT));

    await useAuthStore.getState().login('admin@silverbirch.co.ke', 'password123');

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(state.user?.role).toBe('superadmin');
    expect(state.user?.email).toBe('admin@silverbirch.co.ke');
    expect(state.accessToken).toBe(SUPERADMIN_JWT);
    expect(state.mfaRequired).toBe(false);
    expect(mockLogin).toHaveBeenCalledWith({
      email: 'admin@silverbirch.co.ke',
      password: 'password123',
    });
  });

  it('login flags the MFA challenge instead of authenticating when required', async () => {
    mockLogin.mockResolvedValue({
      ...loginEnvelope(SUPERADMIN_JWT),
      mfa_required: true,
      mfa_token: 'mfa-token-123',
    });

    await useAuthStore.getState().login('admin@silverbirch.co.ke', 'password123');

    const state = useAuthStore.getState();
    expect(state.mfaRequired).toBe(true);
    expect(state.mfaToken).toBe('mfa-token-123');
    expect(state.isAuthenticated).toBe(false);
  });

  it('propagates login failures and leaves the store unauthenticated', async () => {
    mockLogin.mockRejectedValue(new ApiError('Invalid credentials', 401));

    await expect(
      useAuthStore.getState().login('admin@silverbirch.co.ke', 'wrong-password')
    ).rejects.toThrow('Invalid credentials');

    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });

  it('preserves the known user when session restoration hits a transient API error', async () => {
    useAuthStore.setState({
      user: {
        id: '22222222-2222-2222-2222-222222222222',
        email: 'member@silverbirch.co.ke',
        first_name: 'Mem',
        last_name: 'Ber',
        role: 'member',
        permissions: ['profile:view'],
        avatarInitials: 'MB',
      },
      isAuthenticated: true,
    });
    mockGetSession.mockRejectedValue(new ApiError('Backend unavailable', 503));

    await useAuthStore.getState().restoreSession();

    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    expect(useAuthStore.getState().user?.email).toBe('member@silverbirch.co.ke');
  });

  it('clears the user when session restoration returns unauthorized', async () => {
    mockGetSession.mockRejectedValue(new ApiError('Not authenticated', 401));

    await useAuthStore.getState().restoreSession();

    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(useAuthStore.getState().user).toBeNull();
  });

  it('logout clears the session', async () => {
    mockLogin.mockResolvedValue(loginEnvelope(MEMBER_JWT));
    await useAuthStore.getState().login('member@silverbirch.co.ke', 'password123');
    expect(useAuthStore.getState().isAuthenticated).toBe(true);

    mockLogout.mockResolvedValue(undefined);
    await useAuthStore.getState().logout();

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(false);
    expect(state.user).toBeNull();
    expect(state.accessToken).toBeNull();
    expect(mockLogout).toHaveBeenCalled();
  });

  it('hasPermission honours the superadmin wildcard', async () => {
    mockLogin.mockResolvedValue(loginEnvelope(SUPERADMIN_JWT));
    await useAuthStore.getState().login('a@b.co', 'password123');
    expect(useAuthStore.getState().hasPermission('anything:atall')).toBe(true);
  });

  it('hasPermission is denied for ungranted members', async () => {
    mockLogin.mockResolvedValue(loginEnvelope(MEMBER_JWT));
    await useAuthStore.getState().login('m@b.co', 'password123');
    const store = useAuthStore.getState();
    expect(store.hasPermission('profile:view')).toBe(true);
    expect(store.hasPermission('payments:manage')).toBe(false);
  });
});

// ─── API client ──────────────────────────────────────────────────────────────

describe('apiClient', () => {
  const originalFetch = global.fetch;

  /** Build the minimal fetch-Response shape the ApiClient consumes. */
  const mockResponse = (payload: unknown, status: number) => ({
    status,
    ok: status >= 200 && status < 300,
    headers: {
      get: (name: string) => (name.toLowerCase() === 'content-type' ? 'application/json' : null),
    },
    json: async () => (payload === '' ? {} : payload),
    text: async () => (typeof payload === 'string' ? payload : JSON.stringify(payload)),
  });

  afterEach(() => {
    global.fetch = originalFetch;
    jest.restoreAllMocks();
  });

  it('unwraps the { success, data, message } envelope', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(mockResponse({ success: true, data: { id: 7 }, message: 'ok' }, 200));
    const result = await apiClient.get<{ id: number }>('/anything');
    expect(result).toEqual({ id: 7 });
  });

  it('passes through raw JSON payloads (CRUD endpoints)', async () => {
    global.fetch = jest.fn().mockResolvedValue(mockResponse([{ id: 1 }], 200));
    const result = await apiClient.get<unknown[]>('/anything');
    expect(result).toEqual([{ id: 1 }]);
  });

  it('throws ApiError Unauthorized on 401', async () => {
    global.fetch = jest.fn().mockResolvedValue(mockResponse('', 401));
    await expect(apiClient.get('/protected')).rejects.toMatchObject({
      name: 'ApiError',
      statusCode: 401,
    });
  });

  it('surfaces backend envelope messages on error responses', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(
        mockResponse({ success: false, message: 'Plot not found', data: null }, 404)
      );
    await expect(apiClient.get('/plots/999')).rejects.toThrow('Plot not found');
  });

  it('maps network failures to a Network Error ApiError', async () => {
    global.fetch = jest.fn().mockRejectedValue(new TypeError('Failed to fetch'));
    await expect(apiClient.get('/anything')).rejects.toMatchObject({
      name: 'ApiError',
      statusCode: 0,
    });
  });

  it('sends credentials so the HttpOnly session cookie travels with the request', async () => {
    const fetchMock = jest.fn().mockResolvedValue(mockResponse({ ok: true }, 200));
    global.fetch = fetchMock;
    await apiClient.get('/anything');
    expect(fetchMock).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({ credentials: 'include' })
    );
  });
});

// ─── RouteRedirect ───────────────────────────────────────────────────────────

describe('RouteRedirect', () => {
  it('renders the loading state and performs a client-side replace', async () => {
    render(<RouteRedirect to="/sign-up-login-screen" />);
    expect(screen.getByText('Redirecting…')).toBeInTheDocument();
    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith('/sign-up-login-screen');
    });
  });
});
