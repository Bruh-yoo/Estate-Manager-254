import { SILVERBIRCH_BRANDING } from '@/config/silverbirch-branding';

export interface EstateBrandingProfile {
  code: string;
  name: string;
  branding: {
    logo_url?: string | null;
    logo_compact_url?: string | null;
    display_name?: string | null;
    tagline?: string | null;
    colors?: Record<string, string>;
  };
}

/** Apply PDF-aligned tokens to CSS variables used across the app shell. */
export function applyEstateBranding(profile: EstateBrandingProfile): void {
  if (typeof document === 'undefined') return;
  const colors = profile.branding.colors ?? SILVERBIRCH_BRANDING.branding.colors;
  const root = document.documentElement;

  const teal = colors.primary_teal ?? '#004866';
  const tealHover = colors.primary_teal_hover ?? '#00384F';
  const green = colors.leaf_green ?? '#66CB23';
  const greenHover = colors.leaf_green_hover ?? '#55AE1C';
  const bg = colors.background_soft ?? '#F4F7F8';
  const text = colors.text_main ?? '#172B35';
  const muted = colors.text_muted ?? '#657580';
  const card = colors.card ?? '#FFFFFF';
  const border = colors.border ?? '#D9E1E5';

  root.style.setProperty('--primary', teal);
  root.style.setProperty('--primary-hover', tealHover);
  root.style.setProperty('--primary-foreground', '#FFFFFF');
  root.style.setProperty('--accent', green);
  root.style.setProperty('--accent-hover', greenHover);
  root.style.setProperty('--accent-foreground', text);
  root.style.setProperty('--background', bg);
  root.style.setProperty('--foreground', text);
  root.style.setProperty('--muted-foreground', muted);
  root.style.setProperty('--card', card);
  root.style.setProperty('--card-foreground', text);
  root.style.setProperty('--border', border);
  root.style.setProperty('--ring', green);
  root.style.setProperty('--success', colors.success ?? '#218739');
  root.style.setProperty('--warning', colors.warning ?? '#9A6700');
  root.style.setProperty('--danger', colors.error ?? '#B42318');
  root.dataset.estateCode = profile.code;
}

export function getDefaultSilverBirchProfile(): EstateBrandingProfile {
  return {
    code: SILVERBIRCH_BRANDING.code,
    name: SILVERBIRCH_BRANDING.name,
    branding: SILVERBIRCH_BRANDING.branding,
  };
}
