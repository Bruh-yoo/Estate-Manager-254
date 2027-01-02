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
import { useEstateStore } from '@/store/estateStore';
import type { SessionUser } from '@/types';
import { pickPrimaryRole } from '@/lib/rbac';

// ─── Auth User ────────────────────────────────────────────────────────────────

export interface AuthUser {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: SilverBirchRole;
  permissions: Permission[];
  avatarInitials: string;
  estateId?: number | null;
  estateCode?: string | null;
}

// ─── Store Shape ──────────────────────────────────────────────────────────────

interface AuthState {
  user: AuthUser | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  mfaRequired: boolean;
  mfaEnrollmentRequired: boolean;
  mfaToken: string | null;
  mustChangePassword: boolean;
  passwordChangePrompt: number;
  passwordChangePromptMax: number;
  passwordChangeRequired: boolean;
  /** UI-only: hide modal until next login when prompts < max */
  passwordChangeDismissed: boolean;

  // Actions
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  setTokens: (access: string, refresh: string) => void;
  hasPermission: (permission: Permission) => boolean;
  canAccess: (resource: string, action: string) => boolean;
  initFromStorage: () => void;
  restoreSession: () => Promise<void>;
  resetMfaState: () => void;
  enrollMfa: (secret: string, code: string) => Promise<void>;
  mfaLogin: (mfaToken: string, code: string) => Promise<void>;
  applyPasswordChangeFlags: (flags: {
    must_change_password?: boolean;
    password_change_prompt?: number;
    password_change_prompt_max?: number;
    password_change_required?: boolean;
  }) => void;
  clearPasswordChangeFlags: () => void;
  dismissPasswordChangePrompt: () => void;
}

function applyPwdFlags(
  flags: {
    must_change_password?: boolean;
    password_change_prompt?: number;
    password_change_prompt_max?: number;
    password_change_required?: boolean;
  },
  set: (partial: Partial<AuthState>) => void
) {
  const must = Boolean(flags.must_change_password);
  set({
    mustChangePassword: must,
    passwordChangePrompt: Number(flags.password_change_prompt ?? 0),
    passwordChangePromptMax: Number(flags.password_change_prompt_max ?? 3),
    passwordChangeRequired: Boolean(flags.password_change_required),
    passwordChangeDismissed: must ? false : true,
  });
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
 * Permission heuristic — used only when JWT/session has no `roles` claim.
 */
function deriveRoleFromPermissions(permissions: string[]): SilverBirchRole {
  if (permissions.includes('*:all') || permissions.includes('*')) return 'superadmin';
  if (permissions.some(p => p.startsWith('users:') || p.startsWith('settings:'))) return 'admin';
  if (
    permissions.some(p => p.startsWith('payments:manage') || p.startsWith('contributions:manage'))
  )
    return 'finance';
  if (permissions.some(p => p.startsWith('governance:'))) return 'board';
  if (permissions.some(p => p.startsWith('cameras:') || p.startsWith('incidents:')))
    return 'security';
  return 'member';
}

function resolveRole(
  roles: string[] | undefined,
  permissions: string[],
  singular?: string
): SilverBirchRole {
  if (roles && roles.length > 0) return pickPrimaryRole(roles);
  if (singular && ROLE_PRIORITY_INCLUDES(singular)) return singular as SilverBirchRole;
  return deriveRoleFromPermissions(permissions);
}

function ROLE_PRIORITY_INCLUDES(name: string): boolean {
  return ['superadmin', 'admin', 'finance', 'board', 'security', 'member'].includes(name);
}

function buildUserFromSessionUser(user: SessionUser): AuthUser {
  const permissions = user.permissions ?? [];
  const role = resolveRole(user.roles, permissions);
  const firstName = user.first_name ?? 'User';
  const lastName = user.last_name ?? '';
  return {
    id: user.id,
    email: user.email,
    first_name: firstName,
    last_name: lastName,
    role,
    permissions: permissions.length > 0 ? permissions : flattenPermissions(role),
    avatarInitials: `${firstName[0] ?? 'U'}${lastName[0] ?? ''}`.toUpperCase(),
    estateId: user.estate_id ?? null,
    estateCode: null,
  };
}

function buildUserFromJWT(accessToken: string, _refreshToken: string): AuthUser | null {
  try {
    const claims = jwtDecode<JWTClaims>(accessToken);
    const permissions = claims.permissions ?? [];
    const role = resolveRole(claims.roles, permissions, claims.role);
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
      estateId: claims.estate_id ?? null,
      estateCode: claims.estate_code ?? null,
    };
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    console.warn(`[authStore] Failed to decode JWT: ${message}`);
    return null;
  }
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
      mfaEnrollmentRequired: false,
      mfaToken: null,
      mustChangePassword: false,
      passwordChangePrompt: 0,
      passwordChangePromptMax: 3,
      passwordChangeRequired: false,
      passwordChangeDismissed: true,

      /**
       * Login — calls POST /auth/login, stores tokens, decodes JWT into user.
       */
      login: async (email: string, password: string) => {
        set({ isLoading: true, mfaRequired: false, mfaToken: null });
        try {
          const response: any = await authApi.login({ email, password });

          if (response.mfa_enrollment_required) {
            set({
              isLoading: false,
              mfaRequired: false,
              mfaEnrollmentRequired: true,
              mfaToken: response.mfa_token,
            });
            applyPwdFlags(response, set);
            throw new Error('MFA enrollment required. Complete MFA setup to continue.');
          }

          if (response.mfa_required) {
            set({
              mfaRequired: true,
              mfaToken: response.mfa_token,
              isLoading: false,
            });
            applyPwdFlags(response, set);
            return;
          }

          const { access_token, refresh_token } = response;
          const user = buildUserFromJWT(access_token, refresh_token);
          if (!user) {
            throw new Error('Login succeeded but the session token could not be read. Try again.');
          }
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
          applyPwdFlags(response, set);
          void useEstateStore.getState().loadForSession();
        } catch (error) {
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

          // Access/refresh tokens live in HttpOnly cookies that only the
          // backend can set and clear (POST /auth/logout). No JS cookie
          // write is possible or needed here; the edge middleware reads the
          // backend-managed `access_token` cookie.
          useEstateStore.getState().clear();
          set({
            user: null,
            accessToken: null,
            refreshToken: null,
            isAuthenticated: false,
            mustChangePassword: false,
            passwordChangePrompt: 0,
            passwordChangeRequired: false,
            passwordChangeDismissed: true,
          });
        }
      },

      applyPasswordChangeFlags: flags => applyPwdFlags(flags, set),

      clearPasswordChangeFlags: () =>
        set({
          mustChangePassword: false,
          passwordChangePrompt: 0,
          passwordChangeRequired: false,
          passwordChangeDismissed: true,
        }),

      dismissPasswordChangePrompt: () => {
        const { passwordChangeRequired } = get();
        if (passwordChangeRequired) return;
        set({ passwordChangeDismissed: true, mustChangePassword: false });
      },

      /**
       * Set tokens directly (used after token refresh).
       */
      setTokens: (access: string, refresh: string) => {
        tokenStorage.setTokens(access, refresh);
        const user = buildUserFromJWT(access, refresh);
        set({ accessToken: access, refreshToken: refresh, user, isAuthenticated: true });
        void useEstateStore.getState().loadForSession();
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

      restoreSession: async () => {
        set({ isLoading: true });
        try {
          const session = await authApi.getSession();
          const user = buildUserFromSessionUser(session.user);
          if (session.estate) {
            useEstateStore.getState().applyProfile(
              {
                code: session.estate.code,
                name: session.estate.name,
                branding: session.estate.branding,
              },
              session.estate.id
            );
            user.estateCode = session.estate.code;
            user.estateId = session.estate.id;
          } else {
            void useEstateStore.getState().loadForSession();
          }
          set({
            user,
            isAuthenticated: true,
            accessToken: null,
            refreshToken: null,
            isLoading: false,
          });
          applyPwdFlags(session, set);
        } catch (error) {
          const statusCode =
            error && typeof error === 'object' && 'statusCode' in error
              ? Number((error as { statusCode?: unknown }).statusCode)
              : 0;

          if (statusCode === 401) {
            useEstateStore.getState().clear();
            set({
              user: null,
              isAuthenticated: false,
              accessToken: null,
              refreshToken: null,
              isLoading: false,
              mustChangePassword: false,
              passwordChangePrompt: 0,
              passwordChangeRequired: false,
              passwordChangeDismissed: true,
            });
          } else {
            // Do not silently replace a known authenticated session with Guest
            // when restoration fails because of a network or temporary API error.
            set({ isLoading: false });
          }
        }
      },

      /** Complete MFA enrollment: verify setup code, then prompt re-login */
      enrollMfa: async (secret: string, code: string) => {
        const { mfaToken } = get();
        if (!mfaToken) {
          throw new Error('No MFA token available. Log in again.');
        }
        await authApi.verifyMfaSetup(secret, code, mfaToken);
        set({
          mfaRequired: false,
          mfaEnrollmentRequired: false,
          mfaToken: null,
        });
      },

      /** Verify MFA code and complete login */
      mfaLogin: async (mfaToken: string, code: string) => {
        const response: any = await authApi.verifyMfaLogin(mfaToken, code);
        const { access_token, refresh_token } = response;
        const user = buildUserFromJWT(access_token, refresh_token);
        if (!user) {
          throw new Error('MFA verification succeeded but session could not be read.');
        }
        tokenStorage.setTokens(access_token, refresh_token);
        set({
          user,
          accessToken: access_token,
          refreshToken: refresh_token,
          isAuthenticated: true,
          isLoading: false,
          mfaRequired: false,
          mfaEnrollmentRequired: false,
          mfaToken: null,
        });
        applyPwdFlags(response, set);
        void useEstateStore.getState().loadForSession();
      },

      resetMfaState: () => {
        set({ mfaRequired: false, mfaEnrollmentRequired: false, mfaToken: null });
      },
    }),
    {
      name: 'silverbirch-auth',
      // F-14: tokens are HttpOnly cookies set by the backend; the persisted
      // slice deliberately excludes accessToken/refreshToken so no JWT ever
      // lands in web storage.
      partialize: state => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
