'use client';

import { useEffect } from 'react';
import { useAuthStore } from '@/store/authStore';
import { useEstateStore } from '@/store/estateStore';
import { SILVERBIRCH_ESTATE_CODE } from '@/config/silverbirch-branding';
import { applyEstateBranding, getDefaultSilverBirchProfile } from '@/lib/estate/branding';

/** Syncs estate tenant branding with auth session (backend /estates/*). */
export default function EstateThemeProvider({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore(s => s.isAuthenticated);

  useEffect(() => {
    applyEstateBranding(getDefaultSilverBirchProfile());
    if (isAuthenticated) {
      void useEstateStore.getState().loadForSession();
    } else {
      void useEstateStore.getState().loadPublicByCode(SILVERBIRCH_ESTATE_CODE);
    }
  }, [isAuthenticated]);

  return <>{children}</>;
}
