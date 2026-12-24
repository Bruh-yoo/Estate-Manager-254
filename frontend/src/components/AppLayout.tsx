/**
 * SilverBirch Estate Manager — AppLayout
 * Updated: Framer Motion page transition wrapper in main content area
 */
'use client';
import React, { useState } from 'react';
import Sidebar from './Sidebar';
import Topbar from './Topbar';
import RequireRole from './RequireRole';
import ForcePasswordResetModal from './auth/ForcePasswordResetModal';
import { AnimatePresence } from 'framer-motion';
import { cn } from '@/lib/utils';
import PoweredByFooter from '@/components/layout/PoweredByFooter';
import { useAuthStore } from '@/store/authStore';

interface AppLayoutProps {
  children: React.ReactNode;
  activeRoute?: string;
}

export default function AppLayout({ children, activeRoute }: AppLayoutProps) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const showPasswordModal = useAuthStore(s => s.mustChangePassword && !s.passwordChangeDismissed);

  return (
    <div
      data-app-shell
      className="flex min-h-dvh lg:h-dvh w-full overflow-x-clip lg:overflow-hidden bg-background"
    >
      {showPasswordModal && <ForcePasswordResetModal />}
      {/* Mobile overlay */}
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-foreground/30 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <Sidebar
        collapsed={sidebarCollapsed}
        mobileOpen={mobileSidebarOpen}
        onMobileClose={() => setMobileSidebarOpen(false)}
        activeRoute={activeRoute}
      />

      {/* Main content — offset matches fixed sidebar width on desktop; respects safe areas on mobile */}
      <div
        className={cn(
          'flex flex-col flex-1 min-w-0 lg:overflow-hidden sidebar-transition',
          sidebarCollapsed ? 'lg:pl-[var(--sidebar-collapsed)]' : 'lg:pl-[var(--sidebar-width)]'
        )}
      >
        <Topbar
          sidebarCollapsed={sidebarCollapsed}
          mobileSidebarOpen={mobileSidebarOpen}
          onSidebarCollapse={() => setSidebarCollapsed(prev => !prev)}
          onMobileMenuToggle={() => setMobileSidebarOpen(prev => !prev)}
        />
        <main className="flex-1 min-w-0 lg:overflow-y-auto scrollbar-thin pl-[env(safe-area-inset-left,0px)] pr-[env(safe-area-inset-right,0px)]">
          <div className="max-w-screen-2xl mx-auto px-3 sm:px-4 lg:px-6 xl:px-8 2xl:px-10 py-4 sm:py-6">
            <RequireRole>
              <AnimatePresence mode="wait">
                <div key={typeof window !== 'undefined' ? window.location.pathname : 'static'}>
                  {children}
                </div>
              </AnimatePresence>
            </RequireRole>
          </div>
        </main>
        <PoweredByFooter />
      </div>
    </div>
  );
}
