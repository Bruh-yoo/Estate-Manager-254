/**
 * Active estate tenant (linked to Estate Manager backend /estates/*).
 */
import { create } from 'zustand';
import { estatesApi } from '@/lib/api/estates';
import {
  applyEstateBranding,
  getDefaultSilverBirchProfile,
  type EstateBrandingProfile,
} from '@/lib/estate/branding';
import { SILVERBIRCH_ESTATE_CODE } from '@/config/silverbirch-branding';

interface EstateState {
  profile: EstateBrandingProfile | null;
  estateId: number | null;
  loading: boolean;
  loadForSession: () => Promise<void>;
  loadPublicByCode: (code: string) => Promise<void>;
  applyProfile: (profile: EstateBrandingProfile, estateId?: number | null) => void;
  clear: () => void;
}

export const useEstateStore = create<EstateState>((set, get) => ({
  profile: null,
  estateId: null,
  loading: false,

  applyProfile(profile, estateId = null) {
    set({ profile, estateId: estateId ?? null });
    applyEstateBranding(profile);
  },

  async loadForSession() {
    set({ loading: true });
    try {
      const { estate } = await estatesApi.getMyEstate();
      get().applyProfile(
        {
          code: estate.code,
          name: estate.name,
          branding: estate.branding,
        },
        estate.id
      );
    } catch {
      await get().loadPublicByCode(SILVERBIRCH_ESTATE_CODE);
    } finally {
      set({ loading: false });
    }
  },

  async loadPublicByCode(code: string) {
    set({ loading: true });
    try {
      const { estate } = await estatesApi.getPublicBranding(code);
      get().applyProfile(estate, null);
    } catch {
      get().applyProfile(getDefaultSilverBirchProfile(), null);
    } finally {
      set({ loading: false });
    }
  },

  clear() {
    set({ profile: null, estateId: null, loading: false });
    applyEstateBranding(getDefaultSilverBirchProfile());
  },
}));
