/**
 * Primary-render tests for key portal pages.
 * Network-touching modules are mocked; layout chrome uses the real components.
 */
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';

// Static page imports: the Next.js pages (and their heavy dependency trees —
// framer-motion, react-hook-form, zod, lucide) are transformed ONCE at suite
// load instead of lazily inside each test's async findBy/waitFor window.
// Dynamic import() inside the test body forces a synchronous ts-jest
// transform on first touch; under parallel-worker CPU contention that
// transform can exceed Testing Library's default async timeout and produce
// a flaky failure even though the application code is correct.
import LoginPage from '@/app/sign-up-login-screen/page';
import AdminPage from '@/app/administration/page';
import SecurityPage from '@/app/security-portal/page';
import { PortalProvider } from '@/context/PortalContext';

const mockReplace = jest.fn();
const mockPush = jest.fn();

jest.mock('next/navigation', () => ({
  useRouter: () => ({ replace: mockReplace, push: mockPush, prefetch: jest.fn() }),
  usePathname: () => '/',
  useSearchParams: () => new URLSearchParams(),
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
    render(
      <PortalProvider>
        <LoginPage />
      </PortalProvider>
    );
    expect(await screen.findByText(/welcome back/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/password/i)).toBeInTheDocument();
  });

  it('administration page renders with route guard', async () => {
    render(
      <PortalProvider>
        <AdminPage />
      </PortalProvider>
    );
    // The admin page should render with the AppLayout and Sidebar
    expect(await screen.findByText(/Estate Manager/i)).toBeInTheDocument();
  });

  it('security portal derives KPIs from live backend data', async () => {
    render(
      <PortalProvider>
        <SecurityPage />
      </PortalProvider>
    );

    // 2 of 3 cameras online, 1 open incident, visitor log entries rendered
    await waitFor(() => {
      expect(screen.getByText('2/3')).toBeInTheDocument();
    });
    expect(screen.getByText('Perimeter breach attempt')).toBeInTheDocument();
    expect(screen.getByText('John Doe')).toBeInTheDocument();
  });
});
