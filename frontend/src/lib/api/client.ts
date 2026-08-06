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
// Token Storage
// ═══════════════════════════════════════════════════════════════════════════

export interface StoredTokens {
  accessToken: string;
  refreshToken: string;
  expiresAt: number; // timestamp
}

/**
 * Token storage using sessionStorage (cleared on tab close).
 * Tokens are also sent via HttpOnly cookies by the backend for middleware auth.
 * sessionStorage is preferred over localStorage to limit XSS exposure window.
 */
export const tokenStorage = {
  get(): StoredTokens | null {
    try {
      if (typeof window === 'undefined') return null;
      const stored = sessionStorage.getItem('auth_tokens');
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  },

  set(tokens: StoredTokens): void {
    try {
      if (typeof window === 'undefined') return;
      sessionStorage.setItem('auth_tokens', JSON.stringify(tokens));
    } catch {
      // Silent fail for SSR
    }
  },

  clear(): void {
    try {
      if (typeof window === 'undefined') return;
      sessionStorage.removeItem('auth_tokens');
    } catch {
      // Silent fail
    }
  },

  isExpired(): boolean {
    const stored = this.get();
    if (!stored) return true;
    return Date.now() >= stored.expiresAt;
  },

  getAccess(): string | null {
    const stored = this.get();
    return stored?.accessToken ?? null;
  },

  getRefresh(): string | null {
    const stored = this.get();
    return stored?.refreshToken ?? null;
  },

  setTokens(access: string, refresh: string): void {
    const existing = this.get();
    this.set({
      accessToken: access,
      refreshToken: refresh,
      expiresAt: existing?.expiresAt ?? Date.now() + 60 * 60 * 1000,
    });
  },

  clearTokens(): void {
    this.clear();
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
  private async request<T>(
    endpoint: string,
    options: RequestOptions = {}
  ): Promise<T> {
    const url = new URL(endpoint, this.baseUrl);

    // Add query params
    if (options.params) {
      Object.entries(options.params).forEach(([key, value]) => {
        url.searchParams.append(key, String(value));
      });
    }

    // Get auth token
    const tokens = tokenStorage.get();
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string>),
    };

    if (tokens && !this.isTokenExpired(tokens)) {
      (headers as Record<string, string>)['Authorization'] = `Bearer ${tokens.accessToken}`;
    }

    // Setup abort controller for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), options.timeout || this.timeout);

    try {
      const response = await fetch(url.toString(), {
        ...options,
        headers,
        signal: controller.signal,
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
      if (
        payload &&
        typeof payload === 'object' &&
        'success' in payload &&
        'data' in payload
      ) {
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
  async post<T>(
    endpoint: string,
    body?: any,
    options?: RequestOptions
  ): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  /**
   * PUT request
   */
  async put<T>(
    endpoint: string,
    body?: any,
    options?: RequestOptions
  ): Promise<T> {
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
  async patch<T>(
    endpoint: string,
    body?: any,
    options?: RequestOptions
  ): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'PATCH',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  /**
   * Check if token is expired
   */
  private isTokenExpired(tokens: StoredTokens): boolean {
    return Date.now() >= tokens.expiresAt;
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
