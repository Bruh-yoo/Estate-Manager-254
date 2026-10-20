/**
 * SilverBirch Estate Manager — Sidebar
 *
 * Features:
 *  - Role-based navigation (RBAC — shows only permitted items)
 *  - SilverBirch forest-green theme (#013220)
 *  - Collapsible on desktop, drawer on mobile
 *  - Active route highlighting
 *  - Logout via authStore
 */
'use client';
import React from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { SILVERBIRCH_BRANDING } from '@/config/silverbirch-branding';
import { useEstateStore } from '@/store/estateStore';
import { getDefaultSilverBirchProfile } from '@/lib/estate/branding';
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
  FileText,
  Gavel,
  UserCircle,
  UserCheck,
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
import Icon from '@/components/ui/AppIcon';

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
  /** Roles that can see this item. Empty = all authenticated roles. */
  roles: SilverBirchRole[];
}

/**
 * Navigation items — filtered by role at render time.
 * superadmin sees everything.
 */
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
    id: 'nav-security',
    label: 'Security Portal',
    href: '/security-portal',
    icon: Shield,
    roles: ['superadmin', 'admin', 'security'],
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
  // Visitor Registration (member portal sub-item)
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
  const estateProfile = useEstateStore(s => s.profile) ?? getDefaultSilverBirchProfile();
  const logoUrl =
    estateProfile.branding.logo_url ?? SILVERBIRCH_BRANDING.branding.logo_url;
  const displayName =
    estateProfile.branding.display_name ?? estateProfile.name ?? SILVERBIRCH_BRANDING.name;
  const tagline =
    estateProfile.branding.tagline ?? SILVERBIRCH_BRANDING.branding.tagline;
  const role = user?.role ?? 'member';

  // Filter nav items by role
  const visibleItems = NAV_ITEMS.filter(item => {
    if (item.roles.length === 0) return true;
    if (role === 'superadmin') return true;
    return item.roles.includes(role);
  });

  // Deduplicate by href (some hrefs appear in multiple role groups)
  const deduped = visibleItems.filter(
    (item, idx, arr) => arr.findIndex(i => i.id === item.id) === idx
  );

  const sidebarClasses = [
    'fixed left-0 top-0 z-50 h-full flex flex-col shadow-xl sidebar-transition',
    collapsed ? 'w-16' : 'w-60',
    mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0',
  ].join(' ');

  const handleLogout = async () => {
    await logout();
    window.location.href = '/sign-up-login-screen';
  };

  return (
    <aside className={sidebarClasses} style={{ backgroundColor: 'var(--primary)' }}>
      {/* Logo */}
      <div
        className={`flex items-center gap-3 px-4 py-4 border-b border-white/10 min-h-[64px] ${collapsed ? 'justify-center' : ''}`}
      >
        <div className="flex-shrink-0 w-9 h-9 rounded-xl bg-white/10 border border-white/20 flex items-center justify-center overflow-hidden">
          <Image
            src={logoUrl}
            alt={`${displayName} logo`}
            width={32}
            height={32}
            className="object-contain bg-white rounded-md"
          />
        </div>
        {!collapsed && (
          <div className="flex flex-col min-w-0">
            <span className="text-white font-bold text-sm leading-tight truncate">
              {displayName}
            </span>
            <span className="text-white/50 text-xs truncate">{tagline}</span>
          </div>
        )}
      </div>

      {/* Role badge */}
      {!collapsed && user && (
        <div className="px-4 py-2 border-b border-white/10">
          <span
            className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-semibold capitalize"
            style={{ backgroundColor: 'rgba(53,168,57,0.2)', color: '#35A839' }}
          >
            <span className="w-1.5 h-1.5 rounded-full bg-accent inline-block" />
            {user.role}
          </span>
        </div>
      )}

      {/* Nav items */}
      <nav className="flex-1 overflow-y-auto scrollbar-thin py-3 px-2">
        {!collapsed && <p className="section-label text-white/40 px-2 mb-2 mt-1">Navigation</p>}
        <ul className="space-y-0.5">
          {deduped.map(item => {
            const Icon = item.icon;
            const isActive = activeRoute === item.href;
            return (
              <li key={item.id}>
                <Link
                  href={item.href}
                  onClick={onMobileClose}
                  className={[
                    'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-150 group relative',
                    isActive ? 'text-white' : 'text-white/60 hover:text-white',
                  ].join(' ')}
                  style={isActive ? { backgroundColor: 'rgba(53,168,57,0.25)' } : undefined}
                  onMouseEnter={e => {
                    if (!isActive)
                      (e.currentTarget as HTMLElement).style.backgroundColor =
                        'rgba(255,255,255,0.08)';
                  }}
                  onMouseLeave={e => {
                    if (!isActive) (e.currentTarget as HTMLElement).style.backgroundColor = '';
                  }}
                  title={collapsed ? item.label : undefined}
                >
                  <Icon size={18} className="flex-shrink-0" />
                  {!collapsed && <span className="text-sm font-medium truncate">{item.label}</span>}
                  {!collapsed && item.badge && item.badge > 0 && (
                    <span
                      className="ml-auto text-white text-xs font-bold px-1.5 py-0.5 rounded-full min-w-[18px] text-center"
                      style={{ backgroundColor: 'var(--accent)' }}
                    >
                      {item.badge}
                    </span>
                  )}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Bottom section */}
      <div className="border-t border-white/10 px-2 py-3 space-y-0.5">
        <Link
          href="/estate-manager-dashboard"
          className={`flex items-center gap-3 px-3 py-2.5 rounded-lg w-full text-white/60 hover:text-white transition-all duration-150 ${collapsed ? 'justify-center' : ''}`}
          style={{ display: 'flex' }}
          onMouseEnter={e => {
            (e.currentTarget as HTMLElement).style.backgroundColor = 'rgba(255,255,255,0.08)';
          }}
          onMouseLeave={e => {
            (e.currentTarget as HTMLElement).style.backgroundColor = '';
          }}
        >
          <Settings size={18} />
          {!collapsed && <span className="text-sm font-medium">Settings</span>}
        </Link>
        <button
          onClick={handleLogout}
          className={`flex items-center gap-3 px-3 py-2.5 rounded-lg w-full text-white/60 hover:text-white transition-all duration-150 ${collapsed ? 'justify-center' : ''}`}
          onMouseEnter={e => {
            (e.currentTarget as HTMLElement).style.backgroundColor = 'rgba(255,255,255,0.08)';
          }}
          onMouseLeave={e => {
            (e.currentTarget as HTMLElement).style.backgroundColor = '';
          }}
        >
          <LogOut size={18} />
          {!collapsed && <span className="text-sm font-medium">Sign Out</span>}
        </button>

        {/* Collapse toggle — desktop only */}
        <button
          onClick={onCollapse}
          className="hidden lg:flex items-center gap-3 px-3 py-2.5 rounded-lg w-full text-white/40 hover:text-white/80 transition-all duration-150 mt-2"
          onMouseEnter={e => {
            (e.currentTarget as HTMLElement).style.backgroundColor = 'rgba(255,255,255,0.08)';
          }}
          onMouseLeave={e => {
            (e.currentTarget as HTMLElement).style.backgroundColor = '';
          }}
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          {!collapsed && <span className="text-xs font-medium text-white/40">Collapse</span>}
        </button>
      </div>
    </aside>
  );
}
