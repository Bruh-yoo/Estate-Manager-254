/**
 * SilverBirch Estate Manager — Topbar
 *
 * Features:
 *  - User info from Zustand authStore
 *  - Notifications panel
 *  - Search bar
 *  - SilverBirch theme
 */
'use client';
import React, { useState } from 'react';
import { Menu, Bell, Search, ChevronDown, LogOut, UserCircle } from 'lucide-react';
import { useAuthStore } from '@/store/authStore';

interface TopbarProps {
  onMobileMenuOpen: () => void;
  sidebarCollapsed: boolean;
}

const MOCK_NOTIFICATIONS = [
  { id: 'notif-1', icon: '🔴', msg: 'WO-2026-0047 critical — burst geyser A201', time: '2h ago' },
  { id: 'notif-2', icon: '🟡', msg: 'Gate motor approval pending > KES 5,000', time: '5h ago' },
  { id: 'notif-3', icon: '🔴', msg: 'Member KCA-001 — KES 32,300 arrears overdue', time: '1d ago' },
  { id: 'notif-4', icon: '🟢', msg: 'M-Pesa payment received — KES 4,600', time: '2d ago' },
];

export default function Topbar({ onMobileMenuOpen }: TopbarProps) {
  const [notifOpen, setNotifOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const { user, logout } = useAuthStore();

  const handleLogout = async () => {
    await logout();
    window.location.href = '/sign-up-login-screen';
  };

  const displayName = user
    ? `${user.first_name} ${user.last_name}`.trim() || user.email
    : 'Guest';
  const initials = user?.avatarInitials ?? 'SB';
  const roleLabel = user?.role
    ? user.role.charAt(0).toUpperCase() + user.role.slice(1)
    : '';

  return (
    <header className="h-16 bg-card border-b border-border flex items-center gap-4 px-4 lg:px-6 sticky top-0 z-30 flex-shrink-0">
      {/* Mobile menu */}
      <button
        onClick={onMobileMenuOpen}
        className="lg:hidden p-2 rounded-lg hover:bg-muted transition-colors"
        aria-label="Open navigation menu"
      >
        <Menu size={20} className="text-muted-foreground" />
      </button>

      {/* Search */}
      <div className="flex-1 max-w-md">
        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <input
            type="search"
            placeholder="Search members, plots, payments…"
            className="w-full pl-9 pr-4 py-2 text-sm bg-muted rounded-lg border-0 focus:outline-none focus:ring-2 placeholder:text-muted-foreground"
            style={{ '--tw-ring-color': 'var(--accent)' } as React.CSSProperties}
          />
          <kbd className="hidden md:flex absolute right-3 top-1/2 -translate-y-1/2 items-center gap-0.5 text-xs text-muted-foreground bg-border/60 px-1.5 py-0.5 rounded">
            ⌘K
          </kbd>
        </div>
      </div>

      <div className="flex items-center gap-2 ml-auto">
        {/* Notifications */}
        <div className="relative">
          <button
            onClick={() => { setNotifOpen(!notifOpen); setUserMenuOpen(false); }}
            className="relative p-2 rounded-lg hover:bg-muted transition-colors"
            aria-label="Notifications"
          >
            <Bell size={18} className="text-muted-foreground" />
            <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full border-2 border-card"
              style={{ backgroundColor: 'var(--danger)' }} />
          </button>
          {notifOpen && (
            <div className="absolute right-0 top-12 w-80 bg-card border border-border rounded-xl shadow-lg z-50 scale-in">
              <div className="px-4 py-3 border-b border-border flex items-center justify-between">
                <span className="font-semibold text-sm">Notifications</span>
                <span className="text-xs px-2 py-0.5 rounded-full font-semibold text-white"
                  style={{ backgroundColor: 'var(--danger)' }}>
                  {MOCK_NOTIFICATIONS.length}
                </span>
              </div>
              <div className="divide-y divide-border max-h-72 overflow-y-auto scrollbar-thin">
                {MOCK_NOTIFICATIONS.map((n) => (
                  <div key={n.id} className="px-4 py-3 hover:bg-muted/50 transition-colors cursor-pointer">
                    <div className="flex gap-2.5">
                      <span className="text-base flex-shrink-0">{n.icon}</span>
                      <div className="min-w-0">
                        <p className="text-xs text-foreground leading-snug">{n.msg}</p>
                        <p className="text-xs text-muted-foreground mt-0.5">{n.time}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <div className="px-4 py-2.5 border-t border-border">
                <button className="text-xs font-semibold hover:underline" style={{ color: 'var(--accent)' }}>
                  View all notifications
                </button>
              </div>
            </div>
          )}
        </div>

        {/* User menu */}
        <div className="relative">
          <button
            onClick={() => { setUserMenuOpen(!userMenuOpen); setNotifOpen(false); }}
            className="flex items-center gap-2.5 pl-2 pr-3 py-1.5 rounded-lg hover:bg-muted transition-colors"
          >
            <div className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold"
              style={{ background: 'linear-gradient(135deg, var(--primary) 0%, var(--accent) 100%)' }}>
              {initials}
            </div>
            <div className="hidden md:flex flex-col items-start min-w-0">
              <span className="text-sm font-semibold text-foreground leading-tight">{displayName}</span>
              <span className="text-xs text-muted-foreground leading-tight capitalize">{roleLabel}</span>
            </div>
            <ChevronDown size={14} className="text-muted-foreground hidden md:block" />
          </button>

          {userMenuOpen && (
            <div className="absolute right-0 top-12 w-48 bg-card border border-border rounded-xl shadow-lg z-50 scale-in overflow-hidden">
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