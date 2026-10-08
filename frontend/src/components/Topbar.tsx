/**
 * Estate Manager — Topbar
 *
 * Header with dark luminous green theme.
 * - Sticky, blurred glass effect
 * - Search with command palette
 * - Notifications and user menu
 */
'use client';
import React, { useState, useRef, useEffect } from 'react';
import { Menu, Bell, Search, ChevronDown, LogOut, UserCircle, X } from 'lucide-react';
import { useAuthStore } from '@/store/authStore';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '@/lib/utils';

interface TopbarProps {
  onMobileMenuOpen: () => void;
  sidebarCollapsed: boolean;
}

interface Notification {
  id: string;
  title: string;
  body: string;
  time: string;
  read: boolean;
}

export default function Topbar({ onMobileMenuOpen }: TopbarProps) {
  const [notifOpen, setNotifOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const { user, logout } = useAuthStore();
  const searchInputRef = useRef<HTMLInputElement>(null);

  const handleLogout = async () => {
    await logout();
    window.location.href = '/sign-up-login-screen';
  };

  // Get initials from user name
  const initials =
    user?.first_name && user?.last_name
      ? `${user.first_name[0]}${user.last_name[0]}`.toUpperCase()
      : (user?.avatarInitials ?? 'U');

  const displayName = user ? `${user.first_name} ${user.last_name}`.trim() || user.email : 'Guest';
  const roleLabel = user?.role ? user.role.charAt(0).toUpperCase() + user.role.slice(1) : '';

  // Focus search when opened
  useEffect(() => {
    if (searchOpen && searchInputRef.current) {
      searchInputRef.current.focus();
    }
  }, [searchOpen]);

  // Keyboard shortcut for search
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setSearchOpen(prev => !prev);
      }
      if (e.key === 'Escape') {
        setSearchOpen(false);
        setNotifOpen(false);
        setUserMenuOpen(false);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // Mock notifications
  const notifications: Notification[] = [
    {
      id: '1',
      title: 'Payment Received',
      body: 'KES 12,500 contribution payment confirmed',
      time: '5 min ago',
      read: false,
    },
    {
      id: '2',
      title: 'Visitor Arrived',
      body: 'John Kamau registered at Gate A',
      time: '1 hour ago',
      read: false,
    },
  ];
  const unreadCount = notifications.filter(n => !n.read).length;

  return (
    <>
      <header
        className="sticky top-0 z-40 h-16 backdrop-blur-md border-b border-[var(--border-subtle)] flex items-center gap-4 px-4 lg:px-6"
        style={{ backgroundColor: 'rgba(7, 32, 15, 0.8)' }}
        role="banner"
      >
        {/* Mobile menu trigger */}
        <button
          onClick={onMobileMenuOpen}
          className="lg:hidden p-2 rounded-lg transition-colors hover:bg-[var(--accent-soft)]"
          aria-label="Open navigation menu"
        >
          <Menu size={20} className="text-[var(--text-secondary)]" />
        </button>

        {/* Search */}
        <div className="flex-1 max-w-xl">
          <button
            onClick={() => setSearchOpen(true)}
            className="flex items-center gap-2 w-full px-4 py-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-muted)] hover:border-[var(--border-strong)] transition-all group"
          >
            <Search size={16} className="text-[var(--text-muted)]" aria-hidden="true" />
            <span className="text-sm flex-1 text-left">Search members, plots, payments…</span>
            <kbd className="hidden sm:flex items-center gap-0.5 text-xs text-[var(--text-muted)] bg-[var(--bg-surface)] px-1.5 py-0.5 rounded border border-[var(--border-subtle)]">
              ⌘K
            </kbd>
          </button>
        </div>

        {/* Right actions */}
        <div className="flex items-center gap-1 ml-auto">
          {/* Notifications */}
          <div className="relative">
            <button
              onClick={() => {
                setNotifOpen(!notifOpen);
                setUserMenuOpen(false);
              }}
              className="relative p-2 rounded-lg transition-colors hover:bg-[var(--accent-soft)]"
              aria-label={`Notifications${unreadCount > 0 ? ` (${unreadCount} unread)` : ''}`}
              aria-expanded={notifOpen}
            >
              <Bell size={18} className="text-[var(--text-secondary)]" />
              {unreadCount > 0 && (
                <span
                  className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full"
                  style={{ backgroundColor: 'var(--accent)' }}
                  aria-hidden="true"
                />
              )}
            </button>

            <AnimatePresence>
              {notifOpen && (
                <motion.div
                  initial={{ opacity: 0, y: 8, scale: 0.95 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: 8, scale: 0.95 }}
                  transition={{ duration: 0.15 }}
                  className="absolute right-0 top-14 w-80 bg-[var(--bg-card)] border border-[var(--border-subtle)] rounded-xl shadow-xl overflow-hidden"
                  role="menu"
                >
                  <div className="flex items-center justify-between px-4 py-3 border-b border-[var(--border-subtle)]">
                    <span className="font-semibold text-sm text-[var(--text-primary)]">
                      Notifications
                    </span>
                    {unreadCount > 0 && (
                      <span
                        className="text-xs px-2 py-0.5 rounded-full font-medium"
                        style={{ backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}
                      >
                        {unreadCount}
                      </span>
                    )}
                  </div>
                  <div className="divide-y divide-[var(--border-subtle)] max-h-72 overflow-y-auto scrollbar-thin">
                    {notifications.length > 0 ? (
                      notifications.map(notif => (
                        <button
                          key={notif.id}
                          className={cn(
                            'w-full px-4 py-3 text-left transition-colors hover:bg-[var(--bg-card-hover)]',
                            !notif.read && 'bg-[var(--accent-soft)]/30'
                          )}
                          role="menuitem"
                        >
                          <p className="text-sm font-medium text-[var(--text-primary)]">
                            {notif.title}
                          </p>
                          <p className="text-xs text-[var(--text-muted)] mt-0.5 line-clamp-2">
                            {notif.body}
                          </p>
                          <p className="text-xs text-[var(--text-muted)] mt-1">{notif.time}</p>
                        </button>
                      ))
                    ) : (
                      <div className="px-4 py-8 text-center text-sm text-[var(--text-muted)]">
                        No notifications yet
                      </div>
                    )}
                  </div>
                  <div className="px-4 py-2.5 border-t border-[var(--border-subtle)]">
                    <button className="text-xs font-medium hover:underline w-full text-center text-[var(--accent)]">
                      View all notifications
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* User menu */}
          <div className="relative">
            <button
              onClick={() => {
                setUserMenuOpen(!userMenuOpen);
                setNotifOpen(false);
              }}
              className="flex items-center gap-2.5 pl-2 pr-3 py-1.5 rounded-lg transition-colors hover:bg-[var(--accent-soft)]"
              aria-label="User menu"
              aria-expanded={userMenuOpen}
            >
              <div
                className="w-8 h-8 rounded-full flex items-center justify-center text-[var(--bg-base)] text-xs font-bold"
                style={{ backgroundColor: 'var(--accent)' }}
              >
                {initials}
              </div>
              <div className="hidden md:flex flex-col items-start min-w-0">
                <span className="text-sm font-semibold text-[var(--text-primary)] leading-tight truncate max-w-[120px]">
                  {displayName}
                </span>
                <span className="text-xs text-[var(--text-muted)] leading-tight capitalize">
                  {roleLabel}
                </span>
              </div>
              <ChevronDown
                size={14}
                className="text-[var(--text-muted)] hidden md:block"
                aria-hidden="true"
              />
            </button>

            <AnimatePresence>
              {userMenuOpen && (
                <motion.div
                  initial={{ opacity: 0, y: 8, scale: 0.95 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: 8, scale: 0.95 }}
                  transition={{ duration: 0.15 }}
                  className="absolute right-0 top-14 w-56 bg-[var(--bg-card)] border border-[var(--border-subtle)] rounded-xl shadow-xl overflow-hidden"
                  role="menu"
                >
                  <div className="px-4 py-3 border-b border-[var(--border-subtle)]">
                    <p className="text-sm font-semibold text-[var(--text-primary)] truncate">
                      {displayName}
                    </p>
                    <p className="text-xs text-[var(--text-muted)] truncate">{user?.email}</p>
                  </div>
                  <div className="py-1">
                    <a
                      href="/profile"
                      className="flex items-center gap-2 w-full px-4 py-2.5 text-sm text-[var(--text-primary)] hover:bg-[var(--bg-card-hover)] transition-colors"
                      role="menuitem"
                    >
                      <UserCircle size={16} aria-hidden="true" />
                      My Profile
                    </a>
                    <button
                      onClick={handleLogout}
                      className="flex items-center gap-2 w-full px-4 py-2.5 text-sm text-[var(--danger)] hover:bg-[var(--bg-card-hover)] transition-colors"
                      role="menuitem"
                    >
                      <LogOut size={16} aria-hidden="true" />
                      Sign Out
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </header>

      {/* Search modal overlay */}
      <AnimatePresence>
        {searchOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-start justify-center pt-[20vh] bg-black/60 backdrop-blur-sm"
            onClick={() => setSearchOpen(false)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: -20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: -20 }}
              transition={{ duration: 0.15 }}
              className="w-full max-w-xl mx-4 bg-[var(--bg-card)] border border-[var(--border-subtle)] rounded-xl shadow-2xl overflow-hidden"
              onClick={e => e.stopPropagation()}
            >
              <div className="flex items-center gap-3 px-4 border-b border-[var(--border-subtle)]">
                <Search size={18} className="text-[var(--text-muted)]" aria-hidden="true" />
                <input
                  ref={searchInputRef}
                  type="search"
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                  placeholder="Search members, plots, payments, actions…"
                  className="flex-1 py-4 bg-transparent border-0 outline-none text-[var(--text-primary)] placeholder:text-[var(--text-muted)]"
                  aria-label="Search"
                />
                <kbd className="text-xs text-[var(--text-muted)] bg-[var(--bg-surface)] px-2 py-1 rounded border border-[var(--border-subtle)]">
                  ESC
                </kbd>
              </div>
              <div className="p-4">
                <p className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider mb-2">
                  Quick Actions
                </p>
                <div className="grid grid-cols-2 gap-2">
                  {[
                    { label: 'Pay Contribution', icon: '💰' },
                    { label: 'Register Visitor', icon: '👤' },
                    { label: 'Log Maintenance', icon: '🔧' },
                    { label: 'View Statement', icon: '📄' },
                  ].map(action => (
                    <button
                      key={action.label}
                      className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-[var(--text-primary)] hover:bg-[var(--accent-soft)] transition-colors text-left"
                    >
                      <span>{action.icon}</span>
                      <span>{action.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
