import { apiClient, ApiError } from '@/lib/api/client';
import { canAccessPath, pickPrimaryRole, ROLE_HOME, rolesFromAccessToken } from '@/lib/rbac';
import { estatesApi } from '@/lib/api/estates';
import { useEstateStore } from '@/store/estateStore';

describe('ApiClient HTTP & error handling', () => {
  const originalFetch = global.fetch;

  afterEach(() => {
    global.fetch = originalFetch;
    jest.restoreAllMocks();
  });

  it('appends query params and unwraps { success, data } envelope', async () => {
    const mockFetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => 'application/json' },
      json: async () => ({ success: true, data: { items: [1, 2] }, message: 'ok' }),
    });
    global.fetch = mockFetch as unknown as typeof fetch;

    const result = await apiClient.get<{ items: number[] }>('/finance/gl-accounts', {
      params: { skip: 10, active: true },
    });
    expect(result).toEqual({ items: [1, 2] });
    const calledUrl = String(mockFetch.mock.calls[0][0]);
    expect(calledUrl).toContain('skip=10');
    expect(calledUrl).toContain('active=true');
  });

  it('returns undefined on 204 No Content', async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 204,
      headers: { get: () => null },
    }) as unknown as typeof fetch;

    const res = await apiClient.delete('/finance/transactions/5');
    expect(res).toBeUndefined();
  });

  it('maps 401, 422 Pydantic list detail, 423 lockout, and network errors to ApiError', async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: false,
      status: 401,
      headers: { get: () => 'application/json' },
      json: async () => ({ detail: 'Session invalid' }),
    }) as unknown as typeof fetch;
    await expect(apiClient.get('/members')).rejects.toMatchObject({
      name: 'ApiError',
      statusCode: 401,
      message: 'Session invalid',
    });

    global.fetch = jest.fn().mockResolvedValue({
      ok: false,
      status: 422,
      headers: { get: () => 'application/json' },
      json: async () => ({ detail: [{ loc: ['body', 'amount'], msg: 'must be positive' }] }),
    }) as unknown as typeof fetch;
    await expect(apiClient.post('/payments', { amount: -1 })).rejects.toMatchObject({
      statusCode: 422,
      message: 'amount: must be positive',
    });

    global.fetch = jest.fn().mockResolvedValue({
      ok: false,
      status: 423,
      headers: { get: () => 'application/json' },
      json: async () => ({}),
    }) as unknown as typeof fetch;
    await expect(apiClient.post('/auth/login', {})).rejects.toMatchObject({
      statusCode: 423,
    });

    global.fetch = jest.fn().mockRejectedValue(new TypeError('Failed to fetch'));
    await expect(apiClient.get('/health')).rejects.toBeInstanceOf(ApiError);
  });
});

describe('RBAC helpers & route matrix', () => {
  it('picks highest-priority role and resolves role home', () => {
    expect(pickPrimaryRole(['member', 'finance'])).toBe('finance');
    expect(pickPrimaryRole(['unknown'])).toBe('member');
    expect(ROLE_HOME[pickPrimaryRole(['board'])]).toBe('/board-portal');
  });

  it('enforces protected route access per role', () => {
    expect(canAccessPath('/financial-management', 'finance')).toBe(true);
    expect(canAccessPath('/financial-management', 'member')).toBe(false);
    expect(canAccessPath('/financial-management', 'superadmin')).toBe(true);
    expect(canAccessPath('/profile', 'security')).toBe(true);
  });

  it('decodes roles safely from JWT payload and handles malformed tokens', () => {
    const payload = btoa(JSON.stringify({ sub: 'u1', roles: ['admin', 'board'] }));
    expect(rolesFromAccessToken(`hdr.${payload}.sig`)).toEqual(['admin', 'board']);
    expect(rolesFromAccessToken('not-a-jwt')).toEqual([]);
  });
});

describe('useEstateStore', () => {
  afterEach(() => {
    jest.restoreAllMocks();
    useEstateStore.getState().clear();
  });

  it('loads session estate and falls back to public branding on error', async () => {
    jest.spyOn(estatesApi, 'getMyEstate').mockResolvedValueOnce({
      estate: {
        id: 7,
        code: 'SILVERBIRCH',
        name: 'SilverBirch Estate',
        branding: { primaryColor: '#112233' },
      },
    } as never);

    await useEstateStore.getState().loadForSession();
    expect(useEstateStore.getState().estateId).toBe(7);
    expect(useEstateStore.getState().profile?.code).toBe('SILVERBIRCH');

    jest.spyOn(estatesApi, 'getMyEstate').mockRejectedValueOnce(new Error('401'));
    jest.spyOn(estatesApi, 'getPublicBranding').mockRejectedValueOnce(new Error('offline'));
    await useEstateStore.getState().loadForSession();
    expect(useEstateStore.getState().estateId).toBeNull();
    expect(useEstateStore.getState().loading).toBe(false);
  });
});
