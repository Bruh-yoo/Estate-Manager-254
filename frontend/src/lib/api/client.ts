/**
 * API Client — Base HTTP client for all API calls
 * Handles authentication, token refresh, and standardized error handling
 * Backend: FastAPI (http://localhost:8000/api/v1)
 */

import { JWTClaims } from '@/types';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const API_V1_PREFIX = '/api/v1';
const FULL_API_URL = `${API_BASE_URL}${API_V1_PREFIX}`;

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

export class ApiClient {
  private baseUrl: string;
  private timeout: number;

  constructor(baseUrl: string = FULL_API_URL, timeout: number = 30000) {
    this.baseUrl = baseUrl;
    this.timeout = timeout;
  }

  /**
   * Make HTTP request with authentication
   */
  private async request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
    // Join endpoint onto the versioned base (…/api/v1) without dropping the
    // prefix: per WHATWG URL semantics, `new URL('/x', base)` treats '/x' as
    // origin-absolute and DISCARDS base's path (producing …/auth/login → 404).
    // Stripping the leading slash keeps the version prefix intact.
    const base = this.baseUrl.endsWith('/') ? this.baseUrl : `${this.baseUrl}/`;
    const path = endpoint.startsWith('/') ? endpoint.slice(1) : endpoint;
    const url = new URL(path, base);

    // Add query params
    if (options.params) {
      Object.entries(options.params).forEach(([key, value]) => {
        url.searchParams.append(key, String(value));
      });
    }

    // Get auth token
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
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

      // Handle 401 Unauthorized
      if (response.status === 401) {
        tokenStorage.clear();
        // Trigger logout (handled by auth store)
        throw new ApiError('Unauthorized', 401, 'Session expired. Please login again.');
      }

      if (response.status === 204) {
        return undefined as T;
      }

      const payload = await response.json();

      if (!response.ok) {
        const envelope = payload as Partial<ApiResponse<T>>;
        const message =
          envelope.message ||
          (typeof payload.detail === 'string' ? payload.detail : undefined) ||
          `HTTP ${response.status}`;
        throw new ApiError(message, response.status, envelope.errors ?? payload.detail);
      }

      // Auth endpoints use { success, data, message }; CRUD endpoints return raw JSON
      if (payload && typeof payload === 'object' && 'success' in payload && 'data' in payload) {
        return (payload as ApiResponse<T>).data;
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
