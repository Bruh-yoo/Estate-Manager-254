/**
 * Auth API — Authentication endpoints
 * Handles login, registration, logout, token refresh
 */

import { apiClient } from './client';
import {
  LoginRequest,
  RegisterRequest,
  AuthTokens,
  RegisterResponse,
  SessionResponse,
} from '@/types';

export const authApi = {
  /**
   * Login with email and password
   * POST /api/v1/auth/login
   */
  async login(credentials: LoginRequest): Promise<AuthTokens> {
    return apiClient.post('/auth/login', credentials);
  },

  /** Cookie session — user + linked estate from Estate Manager backend. */
  async getSession(): Promise<SessionResponse> {
    return apiClient.get('/auth/session');
  },

  /**
   * Register new user
   * POST /api/v1/auth/register
   */
  async register(data: RegisterRequest): Promise<RegisterResponse> {
    return apiClient.post('/auth/register', data);
  },

  /**
   * Refresh access token
   * POST /api/v1/auth/refresh
   */
  async refresh(refreshToken: string): Promise<AuthTokens> {
    return apiClient.post('/auth/refresh', { refresh_token: refreshToken });
  },

  /**
   * Logout (clears the backend HttpOnly session cookies).
   * POST /api/v1/auth/logout
   */
  async logout(): Promise<{ success: boolean }> {
    return apiClient.post('/auth/logout', {});
  },

  /**
   * Request password reset
   * POST /api/v1/auth/forgot-password
   */
  async forgotPassword(email: string): Promise<{ success: boolean; message: string }> {
    return apiClient.post('/auth/forgot-password', { email });
  },

  /**
   * Reset password with token
   */
  async resetPassword(
    token: string,
    newPassword: string
  ): Promise<{ success: boolean; message: string }> {
    return apiClient.post('/auth/reset-password', {
      token,
      new_password: newPassword,
    });
  },

  /**
   * Verify MFA login
   */
  async verifyMfaLogin(mfaToken: string, code: string): Promise<AuthTokens> {
    return apiClient.post('/auth/mfa/login', {
      mfa_token: mfaToken,
      code,
    });
  },

  /**
   * Change password while authenticated (clears temporary-password flags).
   * POST /api/v1/auth/change-password
   */
  async changePassword(
    currentPassword: string,
    newPassword: string
  ): Promise<{
    must_change_password: boolean;
    password_change_prompt: number;
    password_change_prompt_max: number;
    password_change_required: boolean;
  }> {
    return apiClient.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    });
  },

  /**
   * Setup MFA - requires Authorization: Bearer <mfaToken>
   * POST /auth/mfa/setup
   */
  async setupMfa(mfaToken: string): Promise<any> {
    return apiClient.post(
      '/auth/mfa/setup',
      {},
      { headers: { Authorization: `Bearer ${mfaToken}` } },
    );
  },

  /**
   * Enable MFA (verify setup) - requires Authorization: Bearer <mfaToken>
   * POST /auth/mfa/verify
   */
  async verifyMfaSetup(secret: string, code: string, mfaToken: string): Promise<any> {
    return apiClient.post(
      '/auth/mfa/verify',
      { secret, code },
      { headers: { Authorization: `Bearer ${mfaToken}` } },
    );
  },

  async webauthnRegisterOptions(token?: string): Promise<any> {
    return apiClient.post('/auth/webauthn/register/options', undefined, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
  },

  async webauthnRegisterVerify(
    response: Record<string, any>,
    challenge: string,
    token?: string
  ): Promise<{ success: boolean; message: string }> {
    return apiClient.post(
      '/auth/webauthn/register/verify',
      { response, challenge },
      { headers: token ? { Authorization: `Bearer ${token}` } : undefined }
    );
  },

  async webauthnLoginOptions(mfaToken: string): Promise<any> {
    return apiClient.post('/auth/webauthn/login/options', { mfa_token: mfaToken });
  },

  async webauthnLoginVerify(
    mfaToken: string,
    response: Record<string, any>,
    challenge: string
  ): Promise<AuthTokens> {
    return apiClient.post('/auth/webauthn/login/verify', {
      mfa_token: mfaToken,
      response,
      challenge,
    });
  },
};

export default authApi;
