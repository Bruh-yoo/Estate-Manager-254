'use client';

import { useEffect } from 'react';
import { useAuthStore } from '@/store/authStore';
import { SILVERBIRCH_ESTATE_CODE } from '@/config/silverbirch-branding';
import {
  applyEstateBranding,
  getDefaultSilverBirchProfile,
  type EstateBrandingProfile,
} from '@/lib/estate/branding';
import { estatesApi } from '@/lib/api/estates';

async function resolveBranding(isAuthenticated: boolean): Promise<EstateBrandingProfile> {
  if (isAuthenticated) {
    try {
      const { estate } = await estatesApi.getMyEstate();
      return {
        code: estate.code,
        name: estate.name,
        branding: estate.branding,
      };
    } catch {
      // fall through
    }
  }
  try {
    const { estate } = await estatesApi.getPublicBranding(SILVERBIRCH_ESTATE_CODE);
    return estate;
  } catch {
    return getDefaultSilverBirchProfile();
  }
}

/** Loads SilverBirch (or user estate) branding and applies design tokens. */
export default function EstateThemeProvider({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore(s => s.isAuthenticated);

  useEffect(() => {
    applyEstateBranding(getDefaultSilverBirchProfile());
    void resolveBranding(isAuthenticated).then(applyEstateBranding);
  }, [isAuthenticated]);

  return <>{children}</>;
}
