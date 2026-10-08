/**
 * Auth API — Authentication endpoints
 * Handles login, registration, logout, token refresh
 */

import { apiClient } from './client';
import { LoginRequest, RegisterRequest, AuthTokens, RegisterResponseData } from '@/types';

export const authApi = {
  /**
   * Login with email and password
   * POST /api/v1/auth/login
   */
  async login(credentials: LoginRequest): Promise<AuthTokens> {
    return apiClient.post('/auth/login', credentials);
  },

  /**
   * Register new user
   * POST /api/v1/auth/register
   * NOTE: apiClient unwraps the { success, data, message } envelope, so the
   * resolved value is RegisterResponseData ({ user_id, email }), not the
   * full envelope.
   */
  async register(data: RegisterRequest): Promise<RegisterResponseData> {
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
   * Setup MFA
   */
  async setupMfa(): Promise<any> {
    return apiClient.post('/auth/mfa/setup');
  },

  /**
   * Enable MFA (verify setup)
   */
  async verifyMfaSetup(secret: string, code: string): Promise<any> {
    return apiClient.post('/auth/mfa/verify', {
      secret,
      code,
    });
  },

  /**
   * Get current user info including roles and permissions
   * GET /api/v1/auth/me
   */
  async getUserInfo(): Promise<any> {
    return apiClient.get('/auth/me');
  },
};

export default authApi;
