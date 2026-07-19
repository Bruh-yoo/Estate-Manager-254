/**
 * SilverBirch Estate Manager — Auth API Module
 * Endpoints: POST /auth/login, /auth/register, /auth/refresh, /auth/logout
 *
 * NOTE: The apiClient response interceptor automatically unwraps the
 * backend envelope ({ success, data, message } → data), so callers
 * receive the inner `data` object directly.
 */

import apiClient, { tokenStorage } from './client';
import type {
  LoginRequest,
  RegisterRequest,
  AuthTokens,
  RegisterResponse,
} from '@/types';

export const authApi = {
  /**
   * Login — POST /auth/login
   * Returns AuthTokens (access_token + refresh_token) on success.
   */
  login: async (credentials: LoginRequest): Promise<AuthTokens> => {
    const { data } = await apiClient.post<AuthTokens>('/auth/login', credentials);
    if (data.access_token) {
      tokenStorage.setTokens(data.access_token, data.refresh_token);
    }
    return data;
  },

  /**
   * Register — POST /auth/register
   * Returns { user_id, email } on success.
   */
  register: async (payload: RegisterRequest): Promise<RegisterResponse['data']> => {
    const { data } = await apiClient.post<RegisterResponse['data']>('/auth/register', payload);
    return data;
  },

  /**
   * Refresh — POST /auth/refresh
   * Called automatically by the interceptor; exposed here for manual use.
   */
  refresh: async (refreshToken: string): Promise<{ access_token: string; token_type: string; expires_in: number }> => {
    const { data } = await apiClient.post<{ access_token: string; token_type: string; expires_in: number }>('/auth/refresh', {
      refresh_token: refreshToken,
    });
    return data;
  },

  /**
   * Logout — POST /auth/logout
   * Clears tokens from storage regardless of API response.
   */
  logout: async (): Promise<void> => {
    try {
      await apiClient.post('/auth/logout');
    } finally {
      tokenStorage.clearTokens();
    }
  },
};