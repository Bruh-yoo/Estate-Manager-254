'use client';

import { useEffect } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useAuthStore } from '@/store/authStore';
import { ROLE_HOME, canAccessPath } from '@/lib/rbac';

/**
 * Client-side role gate for AppLayout pages (belt-and-suspenders with middleware).
 */
export default function RequireRole({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const role = useAuthStore(s => s.user?.role);
  const isAuthenticated = useAuthStore(s => s.isAuthenticated);

  useEffect(() => {
    if (!isAuthenticated || !role) return;
    if (!canAccessPath(pathname, role)) {
      router.replace(ROLE_HOME[role]);
    }
  }, [isAuthenticated, role, pathname, router]);

  if (isAuthenticated && role && !canAccessPath(pathname, role)) {
    return (
      <div className="flex items-center justify-center min-h-[40vh] text-sm text-muted-foreground">
        Redirecting to your portal…
      </div>
    );
  }

  return <>{children}</>;
}
