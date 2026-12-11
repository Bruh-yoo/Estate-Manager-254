/**
 * Primary-render tests for key portal pages.
 * Network-touching modules are mocked; layout chrome uses the real components.
 */
import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';

const mockReplace = jest.fn();
const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({ replace: mockReplace, push: mockPush, prefetch: jest.fn() }),
  usePathname: () => '/',
}));

jest.mock('@/lib/api/auth', () => ({
  authApi: {
    login: jest.fn(),
    register: jest.fn(),
    logout: jest.fn(),
    refresh: jest.fn(),
    verifyMfaLogin: jest.fn(),
  },
}));

jest.mock('@/lib/api/admin', () => ({
  adminApi: {
    getEstateSettings: jest.fn().mockResolvedValue({
      status: 'success',
      estate: {
        id: 1,
        code: 'SB01',
        name: 'SilverBirch Estate',
        description: 'Gated Community',
        branding: {
          display_name: 'SilverBirch',
          tagline: 'Smart Estate Living',
          logo_url: '/assets/logo.png',
        },
      },
    }),
    updateEstateSettings: jest.fn().mockResolvedValue({ status: 'success', estate: {} }),
    listUsers: jest.fn().mockResolvedValue({
      items: [
        {
          id: 'u-1',
          email: 'admin@silverbirch.test',
          phone: null,
          first_name: 'Alice',
          last_name: 'Admin',
          is_active: true,
          is_verified: true,
          mfa_enabled: true,
          estate_id: 1,
          roles: ['admin'],
          last_login: null,
          created_at: null,
        },
      ],
      total: 1,
      skip: 0,
      limit: 50,
    }),
    listRoles: jest.fn().mockResolvedValue({
      items: [
        {
          id: 1,
          name: 'admin',
          description: 'Administrator',
          permissions: {},
          is_system_role: true,
          assignable: true,
        },
      ],
    }),
    updateUserStatus: jest.fn(),
    updateUserRoles: jest.fn(),
  },
}));

jest.mock('@/lib/api/audit', () => ({
  auditApi: {
    listLogs: jest.fn().mockResolvedValue({
      items: [
        {
          id: 1,
          user_id: 'u-1',
          estate_id: 1,
          action: 'admin.estate_settings_updated',
          resource_type: 'estate',
          resource_id: '1',
          old_values: null,
          new_values: null,
          ip_address: '127.0.0.1',
          request_id: 'req-1',
          risk_score: 0.1,
          previous_hash: '0'.repeat(64),
          entry_hash: 'abcdef1234567890',
          created_at: '2026-12-10T10:00:00Z',
        },
      ],
      total: 1,
      skip: 0,
      limit: 50,
    }),
    verifyChain: jest.fn().mockResolvedValue({
      valid: true,
      verification_mode: 'estate_digest',
      entries_checked: 1,
      genesis_hash: '0'.repeat(64),
    }),
  },
}));

jest.mock('@/lib/api/security', () => ({
  securityApi: {
    listIncidents: jest.fn().mockResolvedValue([
      {
        id: 1,
        type: 'intrusion',
        severity: 'high',
        description: 'Perimeter breach attempt',
        location: 'North gate',
        status: 'investigating',
      },
      {
        id: 2,
        type: 'noise',
        severity: 'low',
        description: 'Late-night noise complaint',
        location: 'Block B',
        status: 'resolved',
      },
    ]),
    listVisitors: jest.fn().mockResolvedValue([
      {
        id: 10,
        visitor_name: 'John Doe',
        host_unit: 'A12',
        purpose: 'Delivery',
        vehicle_reg: null,
        status: 'checked_in',
        check_in: new Date().toISOString(),
      },
      {
        id: 11,
        visitor_name: 'Jane Roe',
        host_unit: 'C3',
        purpose: 'Guest',
        vehicle_reg: 'KDJ 123A',
        status: 'checked_out',
        check_in: new Date(Date.now() - 86_400_000).toISOString(),
      },
    ]),
    listCameras: jest.fn().mockResolvedValue([
      { id: 1, name: 'Gate cam', location: 'Main gate', status: 'online' },
      { id: 2, name: 'Pool cam', location: 'Pool', status: 'recording' },
      { id: 3, name: 'Back cam', location: 'Perimeter', status: 'offline' },
    ]),
  },
}));

describe('portal primary renders', () => {
  beforeEach(() => {
    mockReplace.mockReset();
    mockPush.mockReset();
  });

  it('login screen shows the sign-in form', async () => {
    const LoginPage = (await import('@/app/sign-up-login-screen/page')).default;
    render(<LoginPage />);
    expect(await screen.findByText(/welcome back/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/password/i)).toBeInTheDocument();
  });

  it('administration page renders live settings and verifies audit hash chain', async () => {
    const AdminPage = (await import('@/app/administration/page')).default;
    render(<AdminPage />);
    expect(await screen.findByDisplayValue('SilverBirch Estate')).toBeInTheDocument();

    fireEvent.click(screen.getByText('System Logs'));
    expect(await screen.findByText('admin.estate_settings_updated')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Verify Hash Chain'));
    expect(
      await screen.findByText(/Audit chain verified \(1 entries, mode: estate_digest\)/i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByText('User Management'));
    expect(await screen.findByText('Alice Admin')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Role Management'));
    expect(await screen.findByText('RBAC Roles')).toBeInTheDocument();
  });

  it('security portal derives KPIs from live backend data', async () => {
    const SecurityPage = (await import('@/app/security-portal/page')).default;
    render(<SecurityPage />);

    // 2 of 3 cameras online, 1 open incident, visitor log entries rendered
    await waitFor(() => {
      expect(screen.getByText('2/3')).toBeInTheDocument();
    });
    expect(screen.getByText('Perimeter breach attempt')).toBeInTheDocument();
    expect(screen.getByText('John Doe')).toBeInTheDocument();
  });
});
