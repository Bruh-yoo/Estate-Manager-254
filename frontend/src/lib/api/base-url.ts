/**
 * API base URL — browser uses same-origin /api/v1 (Next rewrite → FastAPI)
 * so HttpOnly auth cookies work with edge middleware on the frontend host.
 */
export function getApiV1BaseUrl(): string {
  // Trailing slash required: `new URL('/auth/login', base)` drops `/api/v1` when base has no slash.
  if (typeof window !== 'undefined') {
    return `${window.location.origin}/api/v1/`;
  }
  const backend =
    process.env.BACKEND_INTERNAL_URL || process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
  return `${backend.replace(/\/$/, '')}/api/v1/`;
}
