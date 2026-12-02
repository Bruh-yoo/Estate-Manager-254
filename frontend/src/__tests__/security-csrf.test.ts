import { apiClient, getCsrfTokenFromCookie } from '@/lib/api/client';

describe('API client CSRF protection', () => {
  const originalFetch = global.fetch;

  afterEach(() => {
    global.fetch = originalFetch;
    document.cookie = 'csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
    jest.restoreAllMocks();
  });

  it('extracts csrf_token from document.cookie', () => {
    document.cookie = 'csrf_token=test-csrf-value-123; path=/';
    expect(getCsrfTokenFromCookie()).toBe('test-csrf-value-123');
  });

  it('attaches X-CSRF-Token on POST and omits it on GET', async () => {
    document.cookie = 'csrf_token=csrf-secret-xyz; path=/';
    const mockFetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => 'application/json' },
      json: async () => ({ ok: true }),
    });
    global.fetch = mockFetch as unknown as typeof fetch;

    await apiClient.post('/payments', { amount: 100 });
    expect(mockFetch).toHaveBeenCalledTimes(1);
    const postInit = mockFetch.mock.calls[0][1] as RequestInit;
    expect((postInit.headers as Record<string, string>)['X-CSRF-Token']).toBe('csrf-secret-xyz');
    expect(postInit.credentials).toBe('include');

    await apiClient.get('/payments');
    expect(mockFetch).toHaveBeenCalledTimes(2);
    const getInit = mockFetch.mock.calls[1][1] as RequestInit;
    expect((getInit.headers as Record<string, string>)['X-CSRF-Token']).toBeUndefined();
  });
});
