import React from 'react';

/**
 * Estate Manager 254 - HATech Intelligence footer.
 *
 * Single, non-interactive, non-branded (tenant-agnostic) footer.
 * Safe for CSP (no external assets, no links). Works on light and dark
 * backgrounds via Tailwind dark variant.
 *
 * When `root` is true the footer gets a `data-root-footer` attribute so the
 * root layout can hide it on routes that render inside the app shell
 * (AppLayout renders its own footer pinned to the bottom).
 */
export default function PoweredByFooter({ root }: { root?: boolean } = {}) {
  return (
    <footer
      role="contentinfo"
      aria-label="HATech Intelligence footer"
      data-root-footer={root ? '' : undefined}
      className="text-center text-xs text-muted-foreground dark:text-gray-300"
      style={{
        paddingTop: '0.5rem',
        paddingBottom: 'max(0.5rem, env(safe-area-inset-bottom, 0px))',
        paddingLeft: 'max(1rem, env(safe-area-inset-left, 0px))',
        paddingRight: 'max(1rem, env(safe-area-inset-right, 0px))',
      }}
    >
      Built and Powered by HATech Intelligence
    </footer>
  );
}
