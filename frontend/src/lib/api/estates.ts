import { apiClient } from './client';
import type { EstateBrandingProfile } from '@/lib/estate/branding';

export interface EstateProfile extends EstateBrandingProfile {
  id: number;
  description?: string | null;
  is_active?: boolean;
}

export const estatesApi = {
  getPublicBranding(code: string) {
    return apiClient.get<{ status: string; estate: EstateBrandingProfile }>(
      `/estates/public/${encodeURIComponent(code)}`
    );
  },

  getMyEstate() {
    return apiClient.get<{ status: string; estate: EstateProfile }>('/estates/me');
  },
};
