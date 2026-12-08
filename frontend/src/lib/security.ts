import DOMPurify from 'dompurify';

/**
 * Sanitize HTML content to prevent XSS.
 * Use this before rendering any content with dangerouslySetInnerHTML.
 */
export function sanitizeHtml(html: string): string {
  if (!html) return '';
  if (typeof window === 'undefined') {
    // Strip executable/embedded blocks and all HTML tags during SSR where DOMPurify has no DOM.
    return html
      .replace(/<(script|style|iframe|object|embed|svg|math)[^>]*>[\s\S]*?<\/\1>/gi, '')
      .replace(/<[^>]+>/g, '');
  }
  return DOMPurify.sanitize(html);
}

/**
 * Validate that a URL is safe (self-hosted or known safe domains).
 */
export function isSafeUrl(url: string): boolean {
  if (!url) return false;
  if (url.startsWith('//')) return false;
  if (url.startsWith('/') || url.startsWith('./') || url.startsWith('../')) {
    return true;
  }

  try {
    const parsed = new URL(url);
    if (
      parsed.protocol !== 'https:' &&
      !(parsed.protocol === 'http:' && parsed.hostname === 'localhost')
    ) {
      return false;
    }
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
