/**
 * Estate Manager — Sidebar
 *
 * Navigation shell with dark luminous green theme.
 * - Role-based navigation (shows only permitted items)
 * - Collapsible on desktop, drawer on mobile
 * - Active route highlighting with accent pill
 */
'use client';
import React from 'react';
import Link from 'next/link';
import Image from 'next/image';
import {
  LayoutDashboard,
  Building2,
  DollarSign,
  Wrench,
  Home,
  Shield,
  ChevronLeft,
  ChevronRight,
  Settings,
  LogOut,
  Users,
  Camera,
  FileText,
  Gavel,
  UserCircle,
  UserCheck,
  PieChart,
  Hammer,
  Brain,
  Mail,
  BarChart2,
  Cog,
  FileSpreadsheet,
  KeyRound,
} from 'lucide-react';
import { useAuthStore } from '@/store/authStore';
import type { SilverBirchRole } from '@/types';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '@/lib/utils';

interface SidebarProps {
  collapsed: boolean;
  mobileOpen: boolean;
  onCollapse: () => void;
  onMobileClose: () => void;
  activeRoute?: string;
}

interface NavItem {
  id: string;
  label: string;
  href: string;
  icon: React.ElementType;
  badge?: number;
  roles: SilverBirchRole[];
}

const NAV_ITEMS: NavItem[] = [
  // Administration Portal
  {
    id: 'nav-dashboard',
    label: 'Admin Dashboard',
    href: '/estate-manager-dashboard',
    icon: LayoutDashboard,
    roles: ['superadmin', 'admin'],
  },
  {
    id: 'nav-members',
    label: 'Members',
    href: '/members',
    icon: Users,
    roles: ['superadmin', 'admin'],
  },
  {
    id: 'nav-properties',
    label: 'Properties',
    href: '/properties',
    icon: Building2,
    roles: ['superadmin', 'admin'],
  },
  {
    id: 'nav-contributions',
    label: 'Contributions',
    href: '/contributions',
    icon: FileText,
    roles: ['superadmin', 'admin', 'finance'],
  },
  // Governance
  {
    id: 'nav-governance',
    label: 'Governance',
    href: '/governance',
    icon: Gavel,
    roles: ['superadmin', 'admin', 'board'],
  },
  // Finance Portal
  {
    id: 'nav-financials',
    label: 'Finance',
    href: '/financial-management',
    icon: DollarSign,
    roles: ['superadmin', 'admin', 'finance'],
  },
  {
    id: 'nav-finance-analytics',
    label: 'Finance Analytics',
    href: '/finance-analytics',
    icon: PieChart,
    roles: ['superadmin', 'admin', 'finance', 'board'],
  },
  // Maintenance
  {
    id: 'nav-maintenance',
    label: 'Work Orders',
    href: '/maintenance-work-orders',
    icon: Wrench,
    roles: ['superadmin', 'admin', 'finance'],
  },
  // Security
  {
    id: 'nav-security-soc',
    label: 'Security SOC',
    href: '/security-soc',
    icon: Shield,
    roles: ['superadmin', 'admin', 'security'],
  },
  {
    id: 'nav-security',
    label: 'Security Portal',
    href: '/security-portal',
    icon: Camera,
    roles: ['superadmin', 'security'],
  },
  // Communications
  {
    id: 'nav-communications',
    label: 'Communications',
    href: '/communications',
    icon: Mail,
    roles: ['superadmin', 'admin', 'board'],
  },
  // Reports
  {
    id: 'nav-reports',
    label: 'Reports & Analytics',
    href: '/reports',
    icon: BarChart2,
    roles: ['superadmin', 'admin', 'finance', 'board'],
  },
  // AI Center
  {
    id: 'nav-ai-center',
    label: 'AI Control Center',
    href: '/ai-center',
    icon: Brain,
    roles: ['superadmin', 'admin', 'finance', 'board'],
  },
  // Excel Import
  {
    id: 'nav-excel-import',
    label: 'Excel Import',
    href: '/excel-import',
    icon: FileSpreadsheet,
    roles: ['superadmin', 'admin', 'finance'],
  },
  // Member Portal
  {
    id: 'nav-member',
    label: 'Member Portal',
    href: '/member-portal',
    icon: Home,
    roles: ['superadmin', 'member'],
  },
  // Visitor Registration
  {
    id: 'nav-visitor',
    label: 'Register Visitor',
    href: '/visitor-registration',
    icon: UserCheck,
    roles: ['superadmin', 'member'],
  },
  // Tenant Dashboard
  {
    id: 'nav-tenant-dashboard',
    label: 'Tenant Dashboard',
    href: '/tenant-dashboard',
    icon: KeyRound,
    roles: ['superadmin', 'member'],
  },
  // Board Portal
  {
    id: 'nav-board',
    label: 'Board Portal',
    href: '/board-portal',
    icon: Gavel,
    roles: ['superadmin', 'board'],
  },
  // Administration
  {
    id: 'nav-administration',
    label: 'Administration',
    href: '/administration',
    icon: Cog,
    roles: ['superadmin', 'admin'],
  },
  // Profile — visible to all authenticated roles
  {
    id: 'nav-profile',
    label: 'My Profile',
    href: '/profile',
    icon: UserCircle,
    roles: ['superadmin', 'admin', 'finance', 'board', 'security', 'member'],
  },
];

export default function Sidebar({
  collapsed,
  mobileOpen,
  onCollapse,
  onMobileClose,
  activeRoute,
}: SidebarProps) {
  const { user, logout } = useAuthStore();
  const role = user?.role ?? 'member';

  // Filter nav items by role
  const visibleItems = NAV_ITEMS.filter(item => {
    if (item.roles.length === 0) return true;
    if (role === 'superadmin') return true;
    return item.roles.includes(role);
  });

  // Deduplicate by href
  const deduped = visibleItems.filter(
    (item, idx, arr) => arr.findIndex(i => i.id === item.id) === idx
  );

  const sidebarClasses = cn(
    'fixed left-0 top-0 z-50 h-full flex flex-col transition-all duration-300 ease-out',
    collapsed ? 'w-18' : 'w-60',
    mobileOpen ? 'translate-x-0 lg:translate-x-0' : '-translate-x-full lg:translate-x-0'
  );

  const handleLogout = async () => {
    await logout();
    window.location.href = '/sign-up-login-screen';
  };

  // Get initials from user name
  const initials =
    user?.first_name && user?.last_name
      ? `${user.first_name[0]}${user.last_name[0]}`.toUpperCase()
      : (user?.email?.[0]?.toUpperCase() ?? 'U');

  return (
    <>
      {/* Mobile overlay backdrop */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
            onClick={onMobileClose}
          />
        )}
      </AnimatePresence>

      <aside
        className={sidebarClasses}
        style={{ backgroundColor: 'var(--bg-surface)' }}
        role="navigation"
        aria-label="Main navigation"
      >
        {/* Logo block */}
        <div
          className={cn(
            'flex items-center gap-3 px-4 py-4 border-b border-[var(--border-subtle)] min-h-[64px]',
            collapsed ? 'justify-center' : ''
          )}
        >
          <div className="flex-shrink-0 w-9 h-9 rounded-xl bg-[var(--accent-soft)] border border-[var(--border-strong)] flex items-center justify-center overflow-hidden">
            <Image
              src="/assets/images/EM_LOGO-1784445160595.png"
              alt="Estate Manager logo"
              width={32}
              height={32}
              className="object-contain"
            />
          </div>
          <AnimatePresence mode="wait">
            {!collapsed && (
              <motion.div
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                className="flex flex-col min-w-0"
              >
                <span className="text-[var(--text-primary)] font-bold text-sm leading-tight truncate">
                  Estate Manager
                </span>
                <span className="text-[var(--text-muted)] text-xs truncate">Gated Community</span>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Role badge */}
        {!collapsed && user && (
          <div className="px-4 py-3 border-b border-[var(--border-subtle)]">
            <span
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium capitalize"
              style={{ backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}
            >
              <span className="w-1.5 h-1.5 rounded-full bg-[var(--accent)] animate-pulse" />
              {role}
            </span>
          </div>
        )}

        {/* Nav items */}
        <nav className="flex-1 overflow-y-auto scrollbar-thin py-3 px-2">
          {!collapsed && (
            <p className="text-xs font-medium text-[var(--text-muted)] px-3 mb-2 mt-1 uppercase tracking-wider">
              Navigation
            </p>
          )}
          <ul className="space-y-1">
            {deduped.map(item => {
              const Icon = item.icon;
              const isActive = activeRoute === item.href;

              return (
                <li key={item.id}>
                  <Link
                    href={item.href}
                    onClick={onMobileClose}
                    className={cn(
                      'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-150 group relative',
                      isActive
                        ? 'text-[var(--text-primary)]'
                        : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                    )}
                    aria-current={isActive ? 'page' : undefined}
                    title={collapsed ? item.label : undefined}
                  >
                    {/* Active state: left glow bar */}
                    {isActive && (
                      <motion.div
                        layoutId="activeIndicator"
                        className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 rounded-r-full"
                        style={{ backgroundColor: 'var(--accent)' }}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                      />
                    )}

                    <Icon
                      size={18}
                      className={cn(
                        'flex-shrink-0 transition-colors',
                        isActive
                          ? 'text-[var(--accent)]'
                          : 'text-[var(--text-muted)] group-hover:text-[var(--text-secondary)]'
                      )}
                      aria-hidden="true"
                    />
                    <AnimatePresence mode="wait">
                      {!collapsed && (
                        <motion.span
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          exit={{ opacity: 0 }}
                          className={cn(
                            'text-sm font-medium truncate',
                            isActive ? 'text-[var(--accent)]' : ''
                          )}
                        >
                          {item.label}
                        </motion.span>
                      )}
                    </AnimatePresence>

                    {/* Active background pill */}
                    {isActive && !collapsed && (
                      <motion.div
                        layoutId="activeBg"
                        className="absolute inset-0 rounded-lg pointer-events-none"
                        style={{ backgroundColor: 'var(--accent-soft)' }}
                        transition={{ type: 'spring', bounce: 0.2, duration: 0.6 }}
                      />
                    )}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        {/* Bottom section: User card + actions */}
        <div className="border-t border-[var(--border-subtle)] px-3 py-3 space-y-1">
          {/* User card */}
          {!collapsed && user && (
            <div className="flex items-center gap-3 px-2 py-2 mb-2 rounded-lg bg-[var(--bg-card)] border border-[var(--border-subtle)]">
              <div
                className="w-8 h-8 rounded-full flex items-center justify-center text-[var(--bg-base)] text-xs font-bold"
                style={{ backgroundColor: 'var(--accent)' }}
              >
                {initials}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-[var(--text-primary)] truncate">
                  {user.first_name} {user.last_name}
                </p>
                <p className="text-xs text-[var(--text-muted)] capitalize">{role}</p>
              </div>
            </div>
          )}

          {/* Bottom nav items */}
          <Link
            href="/profile"
            className={cn(
              'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-150 group',
              collapsed
                ? 'justify-center'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            )}
          >
            <Settings
              size={18}
              className="text-[var(--text-muted)] group-hover:text-[var(--text-secondary)]"
              aria-hidden="true"
            />
            {!collapsed && <span className="text-sm font-medium">Settings</span>}
          </Link>

          <button
            onClick={handleLogout}
            className={cn(
              'flex items-center gap-3 px-3 py-2.5 rounded-lg w-full transition-all duration-150 group',
              collapsed
                ? 'justify-center'
                : 'text-[var(--text-secondary)] hover:text-[var(--danger)]'
            )}
          >
            <LogOut
              size={18}
              className="text-[var(--text-muted)] group-hover:text-[var(--danger)]"
              aria-hidden="true"
            />
            {!collapsed && <span className="text-sm font-medium">Sign Out</span>}
          </button>

          {/* Collapse toggle — desktop only */}
          <button
            onClick={onCollapse}
            className="hidden lg:flex items-center gap-3 px-3 py-2.5 rounded-lg w-full transition-all duration-150 group text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? (
              <ChevronRight size={16} aria-hidden="true" />
            ) : (
              <>
                <ChevronLeft size={16} aria-hidden="true" />
                <span className="text-sm font-medium">Collapse</span>
              </>
            )}
          </button>
        </div>
      </aside>
    </>
  );
}
