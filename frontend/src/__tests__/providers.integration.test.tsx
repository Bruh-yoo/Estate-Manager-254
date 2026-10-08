import React from 'react';
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';

import LoginPage from '@/app/sign-up-login-screen/page';
import AccessRestricted from '@/app/access-restricted';
import { Providers } from '@/app/providers';
import * as PortalModule from '@/context/PortalContext';
import { useAuthStore } from '@/store/authStore';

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

describe('Providers integration', () => {
  it('renders the login page with real Providers (no PortalProvider wrapper in test)', async () => {
    const spy = jest.spyOn(PortalModule, 'PortalProvider');

    render(
      <Providers>
        <LoginPage />
      </Providers>
    );

    expect(await screen.findByText(/welcome back/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/password/i)).toBeInTheDocument();

    // Ensure PortalProvider was rendered once at the root
    expect(spy).toHaveBeenCalledTimes(1);

    spy.mockRestore();
  });

  it('renders access-restricted page with Providers without explicit PortalProvider', async () => {
    const spy = jest.spyOn(PortalModule, 'PortalProvider');

    // Ensure the auth store reflects an authenticated user so the access-restricted
    // page does not show the loading skeleton.
    useAuthStore.setState({
      isLoading: false,
      isAuthenticated: true,
      user: {
        id: 'u1',
        email: 'a@b.co',
        first_name: 'T',
        last_name: 'User',
        role: 'member',
        permissions: [],
        avatarInitials: 'TU',
      },
    });

    render(
      <Providers>
        <AccessRestricted />
      </Providers>
    );

    expect(await screen.findByText(/access restricted/i)).toBeInTheDocument();
    expect(screen.getByText(/choose a different portal/i)).toBeInTheDocument();

    expect(spy).toHaveBeenCalledTimes(1);

    spy.mockRestore();
  });
});
