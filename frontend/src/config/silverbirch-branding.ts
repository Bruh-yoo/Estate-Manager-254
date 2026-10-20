/**
 * SilverBirch Estate — design tokens from requirements PDF (Oct 2026).
 * Used as login-screen fallback before /estates/public/SILVERBIRCH loads.
 */
export const SILVERBIRCH_ESTATE_CODE = 'SILVERBIRCH';

export const SILVERBIRCH_BRANDING = {
  code: SILVERBIRCH_ESTATE_CODE,
  name: 'SilverBirch Estate',
  branding: {
    logo_url: '/estates/silverbirch/logo-primary.jpg',
    logo_compact_url: '/estates/silverbirch/logo-primary.jpg',
    display_name: 'SilverBirch Estate',
    tagline: 'Nairobi, Kenya',
    colors: {
      primary_teal: '#004866',
      primary_teal_hover: '#00384F',
      leaf_green: '#66CB23',
      leaf_green_hover: '#55AE1C',
      slate_gray: '#808A96',
      text_main: '#172B35',
      text_muted: '#657580',
      background_soft: '#F4F7F8',
      card: '#FFFFFF',
      border: '#D9E1E5',
      success: '#218739',
      warning: '#9A6700',
      error: '#B42318',
    },
  },
} as const;

export type EstateBrandingColors = typeof SILVERBIRCH_BRANDING.branding.colors;
