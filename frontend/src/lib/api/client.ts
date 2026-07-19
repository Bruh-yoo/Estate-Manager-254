/**
 * SilverBirch Estate Manager — Axios API Client
 *
 * Base URL: NEXT_PUBLIC_API_URL/api/v1
 * Features:
 *  - JWT Authorization header injection
 *  - One-shot 401 refresh-and-retry
 *  - Logout on second 401 failure
 *  - Typed request/response helpers
 *  - Automatic response envelope unwrapping ({ success, data, message } → data)
 */

import axios, { AxiosInstance, AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios';

// ─── Base URL ─────────────────────────────────────────────────────────────────

const BASE_URL = `${process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'}/api/v1`;

// ─── Token Storage ────────────────────────────────────────────────────────────

/**
 * Secure-ish token storage using sessionStorage (cleared on tab close).
 * For production, consider httpOnly cookies via a BFF proxy.
 */
const TOKEN_KEY = 'sb_access_token';
const REFRESH_KEY = 'sb_refresh_token';

export const tokenStorage = {
  getAccess: (): string | null => {
    if (typeof window === 'undefined') return null;
    return sessionStorage.getItem(TOKEN_KEY);
  },
  getRefresh: (): string | null => {
    if (typeof window === 'undefined') return null;
    return sessionStorage.getItem(REFRESH_KEY);
  },
  setTokens: (access: string, refresh: string): void => {
    if (typeof window === 'undefined') return;
    sessionStorage.setItem(TOKEN_KEY, access);
    sessionStorage.setItem(REFRESH_KEY, refresh);
    // Also set a cookie for middleware auth detection
    document.cookie = `auth_token=${access}; path=/; SameSite=Strict`;
  },
  clearTokens: (): void => {
    if (typeof window === 'undefined') return;
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(REFRESH_KEY);
    document.cookie = 'auth_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT';
  },
};

// ─── Axios Instance ───────────────────────────────────────────────────────────

export const apiClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// ─── Response Envelope Types ──────────────────────────────────────────────────

/**
 * Standard backend response envelope.
 * All API responses follow: { success: bool, data: T, message: string, errors?: any }
 */
export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message: string;
  errors?: any;
}

// ─── Response Interceptor — unwrap envelope ───────────────────────────────────

/**
 * Transforms the backend response envelope so that callers receive `data` directly.
 * 
 * Before: { success: true, data: { id: 1, name: "John" }, message: "OK" }
 * After:  { id: 1, name: "John" }
 * 
 * For list endpoints: { success: true, data: [...], message: "OK" } → [...]
 */
apiClient.interceptors.response.use(
  (response) => {
    // Only unwrap if the response body has the envelope shape
    const body = response.data;
    if (body && typeof body === 'object' && 'success' in body && 'data' in body) {
      if (body.success === true) {
        response.data = body.data;
      } else {
        // Return the full envelope on failure so callers can inspect errors
        return Promise.reject(new Error(body.message || 'Request failed'));
      }
    }
    return response;
  },
  (error) => Promise.reject(error)
);

// ─── Request Interceptor — inject Authorization header ────────────────────────

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = tokenStorage.getAccess();
    if (token && config.headers) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ─── Response Interceptor — one-shot 401 refresh-and-retry ───────────────────

let isRefreshing = false;
let failedQueue: Array<{
  resolve: (value: unknown) => void;
  reject: (reason?: unknown) => void;
}> = [];

function processQueue(error: unknown, token: string | null = null) {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
}

// Note: The 401 interceptor is added AFTER the envelope unwrapper,
// so it sees the raw axios error (not the unwrapped response).
const responseInterceptorId = apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config as AxiosRequestConfig & { _retry?: boolean };

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        // Queue requests while refresh is in flight
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        }).then((token) => {
          if (originalRequest.headers) {
            (originalRequest.headers as Record<string, string>)['Authorization'] = `Bearer ${token}`;
          }
          return apiClient(originalRequest);
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      const refreshToken = tokenStorage.getRefresh();
      if (!refreshToken) {
        // No refresh token — force logout
        tokenStorage.clearTokens();
        if (typeof window !== 'undefined') window.location.href = '/sign-up-login-screen';
        return Promise.reject(error);
      }

      try {
        const { data } = await axios.post(`${BASE_URL}/auth/refresh`, {
          refresh_token: refreshToken,
        });
        // Handle both envelope and raw response
        const newAccessToken: string = data.data?.access_token ?? data.access_token;
        tokenStorage.setTokens(newAccessToken, refreshToken);
        processQueue(null, newAccessToken);
        if (originalRequest.headers) {
          (originalRequest.headers as Record<string, string>)['Authorization'] = `Bearer ${newAccessToken}`;
        }
        return apiClient(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        tokenStorage.clearTokens();
        if (typeof window !== 'undefined') window.location.href = '/sign-up-login-screen';
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;