/**
 * SilverBirch Estate Manager — Zustand Auth Store
 *
 * Manages:
 *  - Authenticated user + JWT claims
 *  - Access/refresh tokens
 *  - RBAC permissions (flattened from role)
 *  - Login / logout actions
 *
 * RBAC: The JWT `permissions` claim is a flattened list e.g. ["payments:manage", "reports:view"].
 * superadmin gets ["*:all"] which bypasses all permission checks.
 */

import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import { jwtDecode } from 'jwt-decode';
import type { SilverBirchRole, Permission, JWTClaims } from '@/types';
import { ROLE_PERMISSIONS } from '@/types';
import { tokenStorage } from '@/lib/api/client';
import { authApi } from '@/lib/api/auth';

// ─── Auth User ────────────────────────────────────────────────────────────────

export interface AuthUser {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: SilverBirchRole;
  permissions: Permission[];
  avatarInitials: string;
}

// ─── Store Shape ──────────────────────────────────────────────────────────────

interface AuthState {
  user: AuthUser | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  mfaRequired: boolean;
  mfaToken: string | null;

  // Actions
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  setTokens: (access: string, refresh: string) => void;
  hasPermission: (permission: Permission) => boolean;
  canAccess: (resource: string, action: string) => boolean;
  initFromStorage: () => void;
  resetMfaState: () => void;
}

// ─── Permission Helpers ───────────────────────────────────────────────────────

/**
 * Flatten role permissions map into a list of "resource:action" strings.
 * superadmin gets ["*:all"] which matches everything.
 */
function flattenPermissions(role: SilverBirchRole): Permission[] {
  const map = ROLE_PERMISSIONS[role] ?? {};
  return Object.entries(map).map(([resource, action]) => `${resource}:${action}`);
}

/**
 * Derive role from JWT permissions claim.
 * Falls back to 'member' if no match found.
 */
function deriveRole(permissions: string[]): SilverBirchRole {
  if (permissions.includes('*:all') || permissions.includes('*')) return 'superadmin';
  if (permissions.some((p) => p.startsWith('users:') || p.startsWith('settings:'))) return 'admin';
  if (permissions.some((p) => p.startsWith('payments:manage') || p.startsWith('contributions:manage'))) return 'finance';
  if (permissions.some((p) => p.startsWith('governance:'))) return 'board';
  if (permissions.some((p) => p.startsWith('cameras:') || p.startsWith('incidents:'))) return 'security';
  return 'member';
}

/**
 * Parse JWT and build AuthUser.
 * If JWT lacks role/name claims (backend may not include them), use defaults.
 */
function buildUserFromJWT(accessToken: string, refreshToken: string): AuthUser | null {
  try {
    const claims = jwtDecode<JWTClaims>(accessToken);
    const permissions = claims.permissions ?? [];
    const role = claims.role ?? deriveRole(permissions);
    const firstName = claims.first_name ?? 'User';
    const lastName = claims.last_name ?? '';
    return {
      id: claims.sub,
      email: claims.email ?? '',
      first_name: firstName,
      last_name: lastName,
      role,
      permissions: permissions.length > 0 ? permissions : flattenPermissions(role),
      avatarInitials: `${firstName[0] ?? 'U'}${lastName[0] ?? ''}`.toUpperCase(),
    };
  } catch (error) {
    // ✅ NEW: Log the error instead of silently failing
    const message = error instanceof Error ? error.message : String(error);
    console.warn(`[authStore] Failed to decode JWT: ${message}`);
    return null;
  }
}

// ─── Mock Demo Users (fallback when backend is unavailable) ──────────────────

/**
 * Mock credentials for demo mode.
 * Used as fallback when the real backend is unreachable.
 * ⚠️ ONLY enabled in development — removed in production builds.
 */
const MOCK_DEMO_USERS: Record<string, { password: string; role: SilverBirchRole; first_name: string; last_name: string }> =
  process.env.NODE_ENV !== 'production'
    ? {
        'admin@silverbirch.co.ke':    { password: 'Admin@2026',    role: 'admin',      first_name: 'Admin',    last_name: 'User' },
        'finance@silverbirch.co.ke':  { password: 'Finance@2026',  role: 'finance',    first_name: 'Finance',  last_name: 'Officer' },
        'board@silverbirch.co.ke':    { password: 'Board@2026',    role: 'board',      first_name: 'Board',    last_name: 'Member' },
        'security@silverbirch.co.ke': { password: 'Security@2026', role: 'security',   first_name: 'Security', last_name: 'Guard' },
        'member@silverbirch.co.ke':   { password: 'Member@2026',   role: 'member',     first_name: 'John',     last_name: 'Kamau' },
        'superadmin@silverbirch.co.ke': { password: 'Super@2026',  role: 'superadmin', first_name: 'Super',    last_name: 'Admin' },
      }
    : {};

/**
 * Build a mock AuthUser for demo mode (no real JWT).
 */
function buildMockUser(email: string, role: SilverBirchRole, firstName: string, lastName: string): AuthUser {
  return {
    id: `mock-${role}-001`,
    email,
    first_name: firstName,
    last_name: lastName,
    role,
    permissions: flattenPermissions(role),
    avatarInitials: `${firstName[0] ?? 'U'}${lastName[0] ?? ''}`.toUpperCase(),
  };
}

// ─── Zustand Store ────────────────────────────────────────────────────────────

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: false,
      mfaRequired: false,
      mfaToken: null,

      /**
       * Login — calls POST /auth/login, stores tokens, decodes JWT into user.
       */
      login: async (email: string, password: string) => {
        set({ isLoading: true, mfaRequired: false, mfaToken: null });
        try {
          const response: any = await authApi.login({ email, password });

          if (response.mfa_required || response.mfa_enrollment_required) {
            set({
              mfaRequired: true,
              mfaToken: response.mfa_token,
              isLoading: false
            });
            return;
          }

          const { access_token, refresh_token } = response;
          const user = buildUserFromJWT(access_token, refresh_token);
          // The backend sets HttpOnly cookies (access_token, refresh_token).
          // The middleware reads the HttpOnly `access_token` cookie — no JS cookie write needed.
          tokenStorage.setTokens(access_token, refresh_token);
          set({
            user,
            accessToken: access_token,
            refreshToken: refresh_token,
            isAuthenticated: true,
            isLoading: false,
          });
        } catch (error) {
          // MOCK: Fallback to demo credentials when backend is unavailable
          const mockUser = MOCK_DEMO_USERS[email.toLowerCase()];
          if (mockUser && mockUser.password === password) {
            const user = buildMockUser(email, mockUser.role, mockUser.first_name, mockUser.last_name);
            const mockToken = `mock-token-${mockUser.role}`;

            // ✅ Set cookie for mock token too
            if (typeof window !== 'undefined') {
              document.cookie = `auth_token=${mockToken}; path=/; SameSite=Strict`;
            }

            set({
              user,
              accessToken: mockToken,
              refreshToken: mockToken,
              isAuthenticated: true,
              isLoading: false,
            });
            return;
          }
          set({ isLoading: false });
          throw error;
        }
      },

      /**
       * Logout — calls POST /auth/logout, clears all state and cookie.
       */
      logout: async () => {
        try {
          await authApi.logout();
        } finally {
          tokenStorage.clearTokens();

          // ✅ NEW: Clear the auth_token cookie
          if (typeof window !== 'undefined') {
            document.cookie = 'auth_token=; path=/; expires=Thu, 01 Jan 1970 00:00:01 GMT;';
          }

          set({
            user: null,
            accessToken: null,
            refreshToken: null,
            isAuthenticated: false,
          });
        }
      },

      /**
       * Set tokens directly (used after token refresh).
       */
      setTokens: (access: string, refresh: string) => {
        tokenStorage.setTokens(access, refresh);
        const user = buildUserFromJWT(access, refresh);
        set({ accessToken: access, refreshToken: refresh, user, isAuthenticated: true });
      },

      /**
       * Check if the current user has a specific permission.
       * superadmin (*:all) bypasses all checks.
       */
      hasPermission: (permission: Permission): boolean => {
        const { user } = get();
        if (!user) return false;
        if (user.permissions.includes('*:all') || user.permissions.includes('*')) return true;
        return user.permissions.includes(permission);
      },

      /**
       * Check resource:action permission.
       */
      canAccess: (resource: string, action: string): boolean => {
        return get().hasPermission(`${resource}:${action}`);
      },

      /**
       * Re-hydrate user from stored token on app load.
       */
      initFromStorage: () => {
        const access = tokenStorage.getAccess();
        const refresh = tokenStorage.getRefresh();
        if (access && refresh) {
          const user = buildUserFromJWT(access, refresh);
          if (user) {
            set({ user, accessToken: access, refreshToken: refresh, isAuthenticated: true });
          }
        }
      },

      resetMfaState: () => {
        set({ mfaRequired: false, mfaToken: null });
      },
    }),
    {
      name: 'silverbirch-auth',
      storage: createJSONStorage(() => sessionStorage),
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
