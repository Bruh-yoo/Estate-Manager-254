/**
 * Role-based access — single matrix shared by middleware, Sidebar, and page guards.
 * Role names match backend seeded roles (002_seed_data / JWT `roles` claim).
 */

export type SilverBirchRole = 'superadmin' | 'admin' | 'finance' | 'board' | 'security' | 'member';

export const ROLE_PRIORITY: SilverBirchRole[] = [
  'superadmin',
  'admin',
  'finance',
  'board',
  'security',
  'member',
];

/** Post-login home for each role */
export const ROLE_HOME: Record<SilverBirchRole, string> = {
  superadmin: '/estate-manager-dashboard',
  admin: '/estate-manager-dashboard',
  finance: '/financial-management',
  board: '/board-portal',
  security: '/security-portal',
  member: '/member-portal',
};

/**
 * Protected route prefixes → roles allowed.
 * Must stay aligned with Sidebar NAV_ITEMS.
 */
export const ROUTE_ROLES: { prefix: string; roles: SilverBirchRole[] }[] = [
  { prefix: '/estate-manager-dashboard', roles: ['superadmin', 'admin'] },
  { prefix: '/administration', roles: ['superadmin', 'admin'] },
  { prefix: '/members', roles: ['superadmin', 'admin'] },
  { prefix: '/properties', roles: ['superadmin', 'admin'] },
  { prefix: '/contributions', roles: ['superadmin', 'admin', 'finance'] },
  { prefix: '/excel-import', roles: ['superadmin', 'admin', 'finance'] },
  { prefix: '/maintenance-work-orders', roles: ['superadmin', 'admin', 'finance'] },
  { prefix: '/financial-management', roles: ['superadmin', 'admin', 'finance', 'board'] },
  { prefix: '/reports', roles: ['superadmin', 'admin', 'finance', 'board'] },
  { prefix: '/ai-center', roles: ['superadmin', 'admin', 'finance', 'board'] },
  { prefix: '/governance', roles: ['superadmin', 'admin', 'board'] },
  { prefix: '/communications', roles: ['superadmin', 'admin', 'board'] },
  { prefix: '/board-portal', roles: ['superadmin', 'board'] },
  { prefix: '/security-portal', roles: ['superadmin', 'admin', 'security'] },
  { prefix: '/member-portal', roles: ['superadmin', 'member'] },
  { prefix: '/visitor-registration', roles: ['superadmin', 'member'] },
  { prefix: '/tenant-dashboard', roles: ['superadmin', 'member'] },
  // Shared — any authenticated role
  {
    prefix: '/profile',
    roles: ['superadmin', 'admin', 'finance', 'board', 'security', 'member'],
  },
];

export function pickPrimaryRole(roles: string[] | null | undefined): SilverBirchRole {
  const set = new Set((roles ?? []).map(r => r.toLowerCase()));
  for (const role of ROLE_PRIORITY) {
    if (set.has(role)) return role;
  }
  return 'member';
}

export function rolesAllowedForPath(pathname: string): SilverBirchRole[] | null {
  const match = ROUTE_ROLES.find(
    entry => pathname === entry.prefix || pathname.startsWith(`${entry.prefix}/`)
  );
  return match ? match.roles : null;
}

export function canAccessPath(pathname: string, role: SilverBirchRole): boolean {
  const allowed = rolesAllowedForPath(pathname);
  if (!allowed) return true; // unlisted authenticated routes stay open to any session
  return allowed.includes(role) || role === 'superadmin';
}

/** Decode JWT payload without verifying signature (edge routing only). */
export function rolesFromAccessToken(token: string): string[] {
  try {
    const part = token.split('.')[1];
    if (!part) return [];
    const json = atob(part.replace(/-/g, '+').replace(/_/g, '/'));
    const payload = JSON.parse(json) as { roles?: string[] };
    return Array.isArray(payload.roles) ? payload.roles : [];
  } catch {
    return [];
  }
}
