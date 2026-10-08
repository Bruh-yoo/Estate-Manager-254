'use client';

/**
 * Estate Manager — Multi-Portal Landing Page
 *
 * Liquid glass design with purposeful motion.
 * Route: /
 */

import React, { useEffect, useState, useMemo } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { motion, AnimatePresence, Variants, Easing } from 'framer-motion';
import { ArrowRight, Shield, Eye, FileCheck, Home as HomeIcon } from 'lucide-react';
import { usePortal, PortalId, PORTALS } from '@/context/PortalContext';
import { useAuthStore } from '@/store/authStore';
import { PortalProvider } from '@/context/PortalContext';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';

// Animation variants
const containerVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.2,
    },
  },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 16 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.5,
      ease: [0.22, 1, 0.36, 1] as Easing,
    },
  },
};

const topBarVariants: Variants = {
  hidden: { opacity: 0, y: -20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.4, ease: 'easeOut' as const },
  },
};

// Trust strip items
const TRUST_ITEMS = [
  { icon: <Shield size={14} />, label: 'Secure' },
  { icon: <Eye size={14} />, label: 'Private' },
  { icon: <FileCheck size={14} />, label: 'Audited' },
];

interface PortalCardProps {
  portal: (typeof PORTALS)[PortalId];
  isSelected: boolean;
  onSelect: (id: PortalId) => void;
  index: number;
}

function PortalCard({ portal, isSelected, onSelect, index }: PortalCardProps) {
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onSelect(portal.id);
    }
  };

  return (
    <motion.button
      variants={itemVariants}
      className="glass-portal-card w-full p-6 text-left group cursor-pointer focus:outline-none"
      onClick={() => onSelect(portal.id)}
      onKeyDown={handleKeyDown}
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
      initial="hidden"
      animate="visible"
      transition={{ delay: 0.3 + index * 0.08 }}
      tabIndex={0}
      role="option"
      aria-selected={isSelected}
      aria-label={`${portal.name} Portal: ${portal.tagline}. ${portal.forWho}. ${portal.description}`}
    >
      {/* Icon */}
      <div
        className="w-14 h-14 rounded-2xl bg-[var(--accent-soft)] border border-[var(--border-strong)] 
                   flex items-center justify-center text-[var(--accent)] mb-4
                   group-hover:border-[var(--accent)] group-hover:bg-[var(--accent)]/20 transition-all"
        aria-hidden="true"
      >
        {portal.icon}
      </div>

      {/* Content */}
      <div className="space-y-2">
        <p className="text-xs font-mono tracking-wider text-[var(--accent)] uppercase opacity-80">
          {portal.tagline}
        </p>

        <h2 className="text-xl font-semibold text-[var(--text-primary)]">{portal.name}</h2>

        <p className="text-sm text-[var(--text-secondary)] leading-relaxed">{portal.description}</p>

        <p className="text-xs text-[var(--text-muted)] pt-1">{portal.forWho}</p>
      </div>

      {/* Continue indicator */}
      <div
        className="absolute top-6 right-6 opacity-0 group-hover:opacity-100 
                   group-focus-visible:opacity-100 transition-opacity duration-200"
        aria-hidden="true"
      >
        <div className="w-8 h-8 rounded-full bg-[var(--accent)]/20 flex items-center justify-center">
          <ArrowRight size={16} className="text-[var(--accent)]" />
        </div>
      </div>
    </motion.button>
  );
}

// Top navigation bar
function TopBar() {
  return (
    <motion.header
      variants={topBarVariants}
      initial="hidden"
      animate="visible"
      className="fixed top-0 left-0 right-0 z-50 glass-topbar"
    >
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div
            className="w-10 h-10 rounded-xl bg-[var(--accent-soft)] border border-[var(--border-strong)] 
                        flex items-center justify-center overflow-hidden"
          >
            <img
              src="/assets/images/EM_LOGO-1784445160595.png"
              alt="Estate Manager"
              className="w-8 h-8 object-contain"
            />
          </div>
          <div>
            <p className="text-[var(--text-primary)] font-bold leading-tight">Estate Manager</p>
            <p className="text-[var(--text-muted)] text-xs">254</p>
          </div>
        </div>

        {/* Support link */}
        <a
          href="#"
          className="text-sm text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors"
        >
          Need help?
        </a>
      </div>
    </motion.header>
  );
}

// Ambient background
function AmbientBackground() {
  return (
    <>
      {/* Gradient orbs */}
      <div className="ambient-orb ambient-orb-1" aria-hidden="true" />
      <div className="ambient-orb ambient-orb-2" aria-hidden="true" />
      <div className="ambient-orb ambient-orb-3" aria-hidden="true" />

      {/* Grid overlay */}
      <div className="fixed inset-0 grid-overlay pointer-events-none z-0" aria-hidden="true" />
    </>
  );
}

// Trust strip
function TrustStrip() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ delay: 0.8, duration: 0.5 }}
      className="flex items-center justify-center gap-6 md:gap-12 py-8 trust-strip"
    >
      {TRUST_ITEMS.map((item, i) => (
        <div key={item.label} className="flex items-center gap-2">
          <span className="text-[var(--accent)] opacity-60">{item.icon}</span>
          <span>{item.label}</span>
        </div>
      ))}
    </motion.div>
  );
}

// Loading skeleton while checking auth
function LoadingState() {
  return (
    <div className="flex items-center justify-center min-h-[50vh]">
      <div className="flex flex-col items-center gap-4">
        <Skeleton className="w-12 h-12 rounded-full bg-[var(--accent-soft)]" />
        <Skeleton className="w-48 h-4 rounded bg-[var(--bg-card)]" />
      </div>
    </div>
  );
}

// Landing content wrapped in PortalProvider for SSR compatibility
function LandingContent() {
  const { isAuthenticated, user } = useAuthStore();
  const router = useRouter();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Redirect authenticated users to their default portal
  useEffect(() => {
    if (mounted && isAuthenticated && user?.role) {
      const rolePortals: Record<string, PortalId> = {
        superadmin: 'administration',
        admin: 'administration',
        finance: 'administration',
        board: 'board',
        member: 'resident',
        security: 'resident',
      };
      const defaultPortal = rolePortals[user.role] || 'resident';
      router.push(PORTALS[defaultPortal].route);
    }
  }, [mounted, isAuthenticated, user, router]);

  // Don't render portal-specific content during SSR
  if (!mounted) {
    return (
      <div className="min-h-screen bg-[var(--bg-base)]">
        <AmbientBackground />
        <TopBar />
        <main className="relative z-10 pt-32">
          <div className="max-w-2xl mx-auto px-6 pb-12 text-center">
            <Skeleton className="h-12 w-64 mx-auto bg-[var(--bg-card)]" />
            <Skeleton className="h-6 w-96 mx-auto mt-4 bg-[var(--bg-card)]" />
          </div>
          <div className="max-w-5xl mx-auto px-6 pb-8">
            <div className="grid md:grid-cols-3 gap-6">
              {[1, 2, 3].map(i => (
                <Skeleton key={i} className="h-64 w-full rounded-2xl bg-[var(--bg-card)]" />
              ))}
            </div>
          </div>
        </main>
      </div>
    );
  }

  return <PortalSelector />;
}

// Portal selector component (uses usePortal)
function PortalSelector() {
  const router = useRouter();
  const { selectedPortal, setSelectedPortal } = usePortal();

  return (
    <>
      {/* Hero */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15, duration: 0.5 }}
        className="text-center max-w-2xl mx-auto pt-32 pb-12 px-6"
      >
        <h1 className="text-4xl md:text-5xl font-bold text-[var(--text-primary)] leading-tight mb-4">
          Secure access to your
          <br />
          <span style={{ color: 'var(--accent)' }}>estate portal</span>
        </h1>
        <p className="text-lg text-[var(--text-secondary)] leading-relaxed">
          Choose your portal below to sign in to Estate Manager 254.
        </p>
      </motion.div>

      {/* Portal cards */}
      <motion.main
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="max-w-5xl mx-auto px-6 pb-8"
      >
        <div className="grid md:grid-cols-3 gap-6" role="listbox" aria-label="Select a portal">
          {(Object.keys(PORTALS) as PortalId[]).map((key, index) => (
            <PortalCard
              key={key}
              portal={PORTALS[key]}
              isSelected={selectedPortal === key}
              onSelect={setSelectedPortal}
              index={index}
            />
          ))}
        </div>
      </motion.main>

      {/* Continue CTA */}
      <AnimatePresence>
        {selectedPortal && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 10 }}
            className="fixed bottom-0 left-0 right-0 p-6 bg-gradient-to-t from-[var(--bg-base)] via-[var(--bg-base)]/95 to-transparent"
          >
            <div className="max-w-5xl mx-auto flex items-center justify-between">
              <p className="text-sm text-[var(--text-muted)]">
                Selected:{' '}
                <span className="text-[var(--accent)]">{PORTALS[selectedPortal].name}</span>
              </p>
              <Button
                size="lg"
                onClick={() => router.push(`/sign-up-login-screen?portal=${selectedPortal}`)}
                className="gap-2"
              >
                Continue
                <ArrowRight size={18} />
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Trust strip */}
      <TrustStrip />
    </>
  );
}

export default function HomePage() {
  return (
    <div className="min-h-screen relative overflow-hidden bg-[var(--bg-base)]">
      {/* Skip link for accessibility */}
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <AmbientBackground />
      <TopBar />

      <main id="main-content" className="relative z-10">
        <LandingContent />
      </main>

      {/* Footer */}
      <footer className="relative z-10 py-6 text-center">
        <p className="text-xs text-[var(--text-muted)]">
          © 2026 Estate Manager 254 · Nairobi, Kenya
        </p>
      </footer>
    </div>
  );
}
