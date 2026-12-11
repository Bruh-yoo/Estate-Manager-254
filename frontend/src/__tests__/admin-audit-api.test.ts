import { adminApi } from '@/lib/api/admin';
import { auditApi } from '@/lib/api/audit';

describe('adminApi & auditApi clients', () => {
  const originalFetch = global.fetch;

  afterEach(() => {
    global.fetch = originalFetch;
    jest.restoreAllMocks();
  });

  const mockJson = (data: unknown) => {
    const fn = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => 'application/json' },
      json: async () => data,
    });
    global.fetch = fn as unknown as typeof fetch;
    return fn;
  };

  it('calls admin user, role, and estate endpoints with encoded query/body params', async () => {
    const fn = mockJson({ items: [], total: 0 });
    await adminApi.listUsers({ search: 'alice@example.com', skip: 10, limit: 25 });
    expect(String(fn.mock.calls[0][0])).toContain(
      '/admin/users?search=alice%40example.com&skip=10&limit=25'
    );

    await adminApi.updateUserStatus('user-1', false);
    expect(String(fn.mock.calls[1][0])).toContain('/admin/users/user-1/status');
    expect(fn.mock.calls[1][1]?.method).toBe('PATCH');

    await adminApi.updateUserRoles('user-1', ['finance', 'board']);
    expect(String(fn.mock.calls[2][0])).toContain('/admin/users/user-1/roles');
    expect(fn.mock.calls[2][1]?.method).toBe('PUT');

    await adminApi.listRoles();
    expect(String(fn.mock.calls[3][0])).toContain('/admin/roles');

    await adminApi.getEstateSettings();
    expect(String(fn.mock.calls[4][0])).toContain('/admin/estate');

    await adminApi.updateEstateSettings({ name: 'SilverBirch' });
    expect(String(fn.mock.calls[5][0])).toContain('/admin/estate/settings');
    expect(fn.mock.calls[5][1]?.method).toBe('PATCH');
  });

  it('calls audit log listing and chain verification endpoints', async () => {
    const fn = mockJson({ valid: true, entries_checked: 3 });
    await auditApi.listLogs({ action: 'admin.user_roles_updated', limit: 20 });
    expect(String(fn.mock.calls[0][0])).toContain(
      '/audit/logs?action=admin.user_roles_updated&limit=20'
    );

    await auditApi.verifyChain(1000);
    expect(String(fn.mock.calls[1][0])).toContain('/audit/verify-chain?limit=1000');
  });
});
