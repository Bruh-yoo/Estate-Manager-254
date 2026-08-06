import DOMPurify from 'dompurify';

/**
 * Sanitize HTML content to prevent XSS.
 * Use this before rendering any content with dangerouslySetInnerHTML.
 */
export function sanitizeHtml(html: string): string {
  if (typeof window === 'undefined') {
    // In SSR, return as is (DOMPurify needs a DOM)
    // For full SSR support, use isomorphic-dompurify
    return html;
  }
  return DOMPurify.sanitize(html);
}

/**
 * Validate that a URL is safe (self-hosted or known safe domains).
 */
export function isSafeUrl(url: string): boolean {
  if (!url) return false;
  if (url.startsWith('/') || url.startsWith('./') || url.startsWith('../')) {
    return true;
  }

  try {
    const parsed = new URL(url);
    const safeDomains = [
      'localhost',
      'estatemanager.co.ke',
      'res.cloudinary.com', // Example image host
    ];
    return safeDomains.includes(parsed.hostname);
  } catch {
    return false;
  }
}
