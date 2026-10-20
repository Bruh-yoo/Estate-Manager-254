import { tokenStorage } from './client';
import type { EstateBrandingProfile } from '@/lib/estate/branding';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const API_V1 = `${API_BASE_URL}/api/v1`;

async function estateRequest<T>(endpoint: string, auth = false): Promise<T> {
  const token = auth ? tokenStorage.getAccess() : null;
  const response = await fetch(`${API_V1}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
  if (!response.ok) {
    throw new Error(`Estate API HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const estatesApi = {
  getPublicBranding(code: string) {
    return estateRequest<{ status: string; estate: EstateBrandingProfile }>(
      `/estates/public/${encodeURIComponent(code)}`
    );
  },

  getMyEstate() {
    return estateRequest<{ status: string; estate: EstateBrandingProfile & { id: number } }>(
      '/estates/me',
      true
    );
  },
};
