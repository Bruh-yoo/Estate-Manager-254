/**
 * API Client — Base HTTP client for all API calls
 * Handles authentication, token refresh, and standardized error handling
 * Backend: FastAPI (http://localhost:8000/api/v1)
 */

import { JWTClaims } from '@/types';
import { getApiV1BaseUrl } from './base-url';

// ═══════════════════════════════════════════════════════════════════════════
// Token Storage — secure HttpOnly cookie model (F-14)
// ═══════════════════════════════════════════════════════════════════════════

/**
 * Token storage is cookie-based: the backend sets HttpOnly ``access_token``
 * and ``refresh_token`` cookies on login/refresh, and clears them on logout.
 * No JWT is ever written to web-storage (localStorage/sessionStorage), which
 * would make it readable by any XSS payload.
 *
 * This shim keeps the old ``tokenStorage`` call-sites working as no-ops so
 * consumers (authStore, refresh logic) do not break.
 */
export const tokenStorage = {
  get(): null {
    return null;
  },
  set(_tokens: unknown): void {
    // Intentionally a no-op — tokens live in HttpOnly cookies.
  },
  clear(): void {
    // Intentionally a no-op — the backend clears cookies on logout.
  },
  isExpired(): boolean {
    // Without a readable token we cannot check expiry client-side; rely on 401.
    return false;
  },
  getAccess(): null {
    return null;
  },
  getRefresh(): null {
    return null;
  },
  setTokens(_access: string, _refresh: string): void {
    // Intentionally a no-op — tokens live in HttpOnly cookies.
  },
  clearTokens(): void {
    // Intentionally a no-op — the backend clears cookies on logout.
  },
};

// ═══════════════════════════════════════════════════════════════════════════
// HTTP Client
// ═══════════════════════════════════════════════════════════════════════════

export interface RequestOptions extends RequestInit {
  params?: Record<string, string | number | boolean>;
  timeout?: number;
}

export interface ApiResponse<T = any> {
  success: boolean;
  data: T;
  message: string;
  errors?: Record<string, string[]>;
}

export function getCsrfTokenFromCookie(): string | null {
  if (typeof document === 'undefined' || !document.cookie) {
    return null;
  }
  const match = document.cookie.match(/(?:^|;\s*)csrf_token=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export class ApiClient {
  private timeout: number;

  constructor(timeout: number = 30000) {
    this.timeout = timeout;
  }

  private resolveBaseUrl(): string {
    return getApiV1BaseUrl();
  }

  /**
   * Make HTTP request with authentication
   */
  private buildRequestUrl(endpoint: string): URL {
    const base = this.resolveBaseUrl().replace(/\/?$/, '/');
    const path = endpoint.replace(/^\//, '');
    return new URL(path, base);
  }

  private async request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
    const url = this.buildRequestUrl(endpoint);

    // Add query params
    if (options.params) {
      Object.entries(options.params).forEach(([key, value]) => {
        url.searchParams.append(key, String(value));
      });
    }

    // Get auth / CSRF headers
    const method = (options.method || 'GET').toUpperCase();
    const csrfToken =
      method === 'POST' || method === 'PUT' || method === 'PATCH' || method === 'DELETE'
        ? getCsrfTokenFromCookie()
        : null;
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(csrfToken ? { 'X-CSRF-Token': csrfToken } : {}),
      ...(options.headers as Record<string, string>),
    };

    // Setup abort controller for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), options.timeout || this.timeout);

    try {
      const response = await fetch(url.toString(), {
        ...options,
        method: options.method || 'GET',
        headers,
        signal: controller.signal,
        // F-14: authentication relies on HttpOnly cookies; include them on
        // every request so the backend can validate the session cookie.
        credentials: 'include',
      });

      clearTimeout(timeoutId);

      if (response.status === 204) {
        return undefined as T;
      }

      const contentType =
        (typeof response.headers?.get === 'function'
          ? response.headers.get('content-type')
          : null) ?? '';
      let payload: Record<string, unknown>;
      try {
        payload = contentType.includes('application/json')
          ? await response.json()
          : { detail: await response.text() };
      } catch {
        payload = { detail: 'Invalid response from server' };
      }

      // Handle 401 Unauthorized (after parsing body so login can show server message)
      if (response.status === 401) {
        tokenStorage.clear();
        const detail =
          typeof payload.detail === 'string'
            ? payload.detail
            : 'Session expired. Please login again.';
        throw new ApiError(detail, 401, payload.detail);
      }

      if (!response.ok) {
        const envelope = payload as Partial<ApiResponse<T>>;
        let detailMessage: string | undefined;
        if (typeof payload.detail === 'string') {
          detailMessage = payload.detail;
        } else if (Array.isArray(payload.detail)) {
          detailMessage = payload.detail
            .map((d: { msg?: string; loc?: string[] }) =>
              d.msg ? `${(d.loc ?? []).slice(-1)[0] ?? 'field'}: ${d.msg}` : ''
            )
            .filter(Boolean)
            .join('; ');
        }
        const message =
          envelope.message ||
          detailMessage ||
          (response.status === 401
            ? 'Incorrect email or password'
            : response.status === 423
              ? 'Account temporarily locked — try again in 15 minutes'
              : `HTTP ${response.status}`);
        throw new ApiError(message, response.status, envelope.errors ?? payload.detail);
      }

      // Auth endpoints use { success, data, message }; CRUD endpoints return raw JSON
      if (payload && typeof payload === 'object' && 'success' in payload && 'data' in payload) {
        return (payload as unknown as ApiResponse<T>).data;
      }

      return payload as T;
    } catch (error) {
      clearTimeout(timeoutId);
      throw this.handleError(error);
    }
  }

  /**
   * GET request
   */
  async get<T>(endpoint: string, options?: RequestOptions): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: 'GET' });
  }

  /**
   * POST request
   */
  async post<T>(endpoint: string, body?: any, options?: RequestOptions): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  /**
   * PUT request
   */
  async put<T>(endpoint: string, body?: any, options?: RequestOptions): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'PUT',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  /**
   * DELETE request
   */
  async delete<T>(endpoint: string, options?: RequestOptions): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: 'DELETE' });
  }

  /**
   * PATCH request
   */
  async patch<T>(endpoint: string, body?: any, options?: RequestOptions): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'PATCH',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  /**
   * Check if token is expired
   */
  private isTokenExpired(): boolean {
    // Tokens are HttpOnly cookies managed by the backend; expiry is
    // signalled by 401 responses which trigger the refresh flow.
    return false;
  }

  /**
   * Handle errors
   */
  private handleError(error: any): Error {
    if (error instanceof ApiError) {
      return error;
    }

    if (error instanceof TypeError) {
      if (error.message.includes('Failed to fetch')) {
        return new ApiError('Network Error', 0, 'Unable to connect to server');
      }
      if (error.message === 'AbortError') {
        return new ApiError('Request Timeout', 408, 'Request took too long');
      }
    }

    return new ApiError('Unknown Error', 500, error?.message || 'An unexpected error occurred');
  }
}

/**
 * API Error class
 */
export class ApiError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public details?: any
  ) {
    super(message);
    this.name = 'ApiError';
  }

  isNetworkError(): boolean {
    return this.statusCode === 0;
  }

  isClientError(): boolean {
    return this.statusCode >= 400 && this.statusCode < 500;
  }

  isServerError(): boolean {
    return this.statusCode >= 500;
  }
}

// ═══════════════════════════════════════════════════════════════════════════
// Singleton Instance
// ═══════════════════════════════════════════════════════════════════════════

export const apiClient = new ApiClient();

export default apiClient;
