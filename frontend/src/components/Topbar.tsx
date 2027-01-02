/**
 * SilverBirch Estate Manager — Topbar
 *
 * Features:
 *  - User info from Zustand authStore
 *  - Notifications panel
 *  - Search bar
 *  - Sidebar toggle (mobile drawer + desktop collapse)
 */
'use client';
import React, { useState } from 'react';
import {
  Menu,
  PanelLeftClose,
  PanelLeft,
  Bell,
  Search,
  ChevronDown,
  LogOut,
  UserCircle,
  X,
} from 'lucide-react';
import { useAuthStore } from '@/store/authStore';

interface TopbarProps {
  sidebarCollapsed: boolean;
  mobileSidebarOpen: boolean;
  onSidebarCollapse: () => void;
  onMobileMenuToggle: () => void;
}

export default function Topbar({
  sidebarCollapsed,
  mobileSidebarOpen,
  onSidebarCollapse,
  onMobileMenuToggle,
}: TopbarProps) {
  const [notifOpen, setNotifOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const { user, logout, isLoading } = useAuthStore();

  const handleLogout = async () => {
    await logout();
    window.location.href = '/sign-up-login-screen';
  };

  const displayName = user
    ? `${user.first_name} ${user.last_name}`.trim() || user.email
    : isLoading
      ? 'Restoring session…'
      : 'Not signed in';
  const initials = user?.avatarInitials ?? 'SB';
  const roleLabel = user?.role ? user.role.charAt(0).toUpperCase() + user.role.slice(1) : '';

  return (
    <header
      className="min-h-[var(--topbar-height)] bg-card border-b border-border flex items-center gap-2 sm:gap-3 sticky top-0 z-30 flex-shrink-0"
      style={{
        paddingTop: 'env(safe-area-inset-top, 0px)',
        paddingLeft: 'max(0.75rem, env(safe-area-inset-left, 0px))',
        paddingRight: 'max(0.75rem, env(safe-area-inset-right, 0px))',
      }}
    >
      {/* Sidebar toggle — mobile drawer / desktop collapse */}
      <button
        type="button"
        onClick={onMobileMenuToggle}
        className="lg:hidden inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg hover:bg-muted transition-colors"
        aria-label={mobileSidebarOpen ? 'Close navigation menu' : 'Open navigation menu'}
        aria-expanded={mobileSidebarOpen}
      >
        {mobileSidebarOpen ? (
          <X size={20} className="text-muted-foreground" />
        ) : (
          <Menu size={20} className="text-muted-foreground" />
        )}
      </button>
      <button
        type="button"
        onClick={onSidebarCollapse}
        className="hidden lg:inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg hover:bg-muted transition-colors"
        aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        aria-expanded={!sidebarCollapsed}
      >
        {sidebarCollapsed ? (
          <PanelLeft size={20} className="text-muted-foreground" />
        ) : (
          <PanelLeftClose size={20} className="text-muted-foreground" />
        )}
      </button>

      {/* Search */}
      <div className="flex-1 min-w-0 max-w-xl">
        <div className="relative flex items-center">
          <Search
            size={16}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
          />
          <input
            type="search"
            placeholder="Search members, plots, payments…"
            className="h-10 w-full pl-9 pr-3 md:pr-14 text-sm bg-muted rounded-lg border-0 focus:outline-none focus:ring-2 placeholder:text-muted-foreground"
            style={{ '--tw-ring-color': 'var(--accent)' } as React.CSSProperties}
          />
          <kbd className="hidden md:inline-flex absolute right-3 top-1/2 -translate-y-1/2 items-center gap-0.5 text-xs text-muted-foreground bg-border/60 px-1.5 py-0.5 rounded">
            ⌘K
          </kbd>
        </div>
      </div>

      <div className="flex items-center gap-1 sm:gap-2 shrink-0 ml-auto">
        {/* Notifications */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setNotifOpen(!notifOpen);
              setUserMenuOpen(false);
            }}
            className="relative inline-flex h-10 w-10 items-center justify-center rounded-lg hover:bg-muted transition-colors"
            aria-label="Notifications"
            aria-expanded={notifOpen}
          >
            <Bell size={18} className="text-muted-foreground" />
            <span
              className="absolute top-2 right-2 w-2 h-2 rounded-full border-2 border-card"
              style={{ backgroundColor: 'var(--danger)' }}
            />
          </button>
          {notifOpen && (
            <div className="absolute right-0 top-12 w-[min(20rem,calc(100dvw-1.5rem))] bg-card border border-border rounded-xl shadow-lg z-50 scale-in">
              <div className="px-4 py-3 border-b border-border flex items-center justify-between">
                <span className="font-semibold text-sm">Notifications</span>
                <span
                  className="text-xs px-2 py-0.5 rounded-full font-semibold text-white"
                  style={{ backgroundColor: 'var(--danger)' }}
                >
                  0
                </span>
              </div>
              <div className="divide-y divide-border max-h-72 overflow-y-auto scrollbar-thin">
                <div className="px-4 py-6 text-center text-xs text-muted-foreground">
                  No notifications yet
                </div>
              </div>
              <div className="px-4 py-2.5 border-t border-border">
                <button
                  type="button"
                  className="text-xs font-semibold hover:underline"
                  style={{ color: 'var(--accent)' }}
                >
                  View all notifications
                </button>
              </div>
            </div>
          )}
        </div>

        {/* User menu */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setUserMenuOpen(!userMenuOpen);
              setNotifOpen(false);
            }}
            className="flex items-center gap-2.5 h-10 pl-1 pr-2 sm:pl-2 sm:pr-3 rounded-lg hover:bg-muted transition-colors max-w-[12rem] sm:max-w-none"
            aria-expanded={userMenuOpen}
          >
            <div
              className="w-8 h-8 shrink-0 rounded-full flex items-center justify-center text-white text-xs font-bold"
              style={{
                background: 'linear-gradient(135deg, var(--primary) 0%, var(--accent) 100%)',
              }}
            >
              {initials}
            </div>
            <div className="hidden md:flex flex-col items-start min-w-0 text-left">
              <span className="text-sm font-semibold text-foreground leading-tight truncate max-w-[140px]">
                {displayName}
              </span>
              <span className="text-xs text-muted-foreground leading-tight capitalize truncate max-w-[140px]">
                {roleLabel}
              </span>
            </div>
            <ChevronDown size={14} className="text-muted-foreground hidden md:block shrink-0" />
          </button>

          {userMenuOpen && (
            <div className="absolute right-0 top-12 w-[min(12rem,calc(100dvw-1.5rem))] bg-card border border-border rounded-xl shadow-lg z-50 scale-in overflow-hidden">
              <div className="px-4 py-3 border-b border-border">
                <p className="text-sm font-semibold text-foreground truncate">{displayName}</p>
                <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
              </div>
              <div className="py-1">
                <a
                  href="/profile"
                  className="flex items-center gap-2 w-full px-4 py-2.5 text-sm text-foreground hover:bg-muted transition-colors"
                >
                  <UserCircle size={15} />
                  My Profile
                </a>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex items-center gap-2 w-full px-4 py-2.5 text-sm text-danger hover:bg-muted transition-colors"
                >
                  <LogOut size={15} />
                  Sign Out
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
