/**
 * Primary-render tests for key portal pages.
 * Network-touching modules are mocked; layout chrome uses the real components.
 */
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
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

  it('administration page shows the backend-gap empty states', async () => {
    const AdminPage = (await import('@/app/administration/page')).default;
    render(<AdminPage />);
    expect(await screen.findByText('No settings API yet')).toBeInTheDocument();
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
