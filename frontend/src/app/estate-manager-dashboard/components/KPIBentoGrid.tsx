/**
 * SilverBirch Estate Manager — KPI Bento Grid
 * Live counts from /dashboard/kpis + finance levy metrics (Excel-backed contributions).
 */
'use client';
import React, { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import {
  Building2,
  TrendingUp,
  AlertCircle,
  Wrench,
  FileText,
  Users,
  ShieldCheck,
} from 'lucide-react';
import { motion, useInView, useMotionValue, useSpring } from 'framer-motion';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { financeApi } from '@/lib/api/finance';
import { dashboardApi } from '@/lib/api/dashboard';

function useAnimatedCounter(target: number, duration = 1.5) {
  const motionValue = useMotionValue(0);
  const spring = useSpring(motionValue, { duration: duration * 1000, bounce: 0 });
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    spring.on('change', v => setDisplay(Math.round(v)));
    motionValue.set(target);
    return () => spring.destroy();
  }, [target, motionValue, spring]);

  return display;
}

function AnimatedStatValue({ value, isHero }: { value: string; isHero: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });

  const numMatch = value.match(/[\d.]+/);
  const numericPart = numMatch ? parseFloat(numMatch[0]) : null;
  const prefix = numericPart !== null ? value.slice(0, value.indexOf(numMatch![0])) : '';
  const suffix =
    numericPart !== null ? value.slice(value.indexOf(numMatch![0]) + numMatch![0].length) : '';

  const animated = useAnimatedCounter(inView && numericPart !== null ? numericPart : 0);

  return (
    <div
      ref={ref}
      className={`font-bold font-tabular text-foreground ${isHero ? 'text-4xl' : 'text-2xl'}`}
    >
      {numericPart !== null ? (
        <>
          {prefix}
          {animated}
          {suffix}
        </>
      ) : (
        value
      )}
    </div>
  );
}

const fmtKesShort = (n: number) => {
  if (n >= 1_000_000) return `KES ${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `KES ${Math.round(n / 1_000)}K`;
  return `KES ${Math.round(n).toLocaleString()}`;
};

const COLOR_CLASSES: Record<string, { bg: string; iconColor: string }> = {
  primary: { bg: '#01322015', iconColor: '#013220' },
  warning: { bg: '#FFC10720', iconColor: '#FFC107' },
  danger: { bg: '#E5393520', iconColor: '#E53935' },
  success: { bg: '#35A83920', iconColor: '#35A839' },
  info: { bg: '#1565C020', iconColor: '#1565C0' },
};

const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.07 } },
};

const cardVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.97 },
  visible: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.35, ease: 'easeOut' as const } },
};

export default function KPIBentoGrid() {
  const {
    data: kpis,
    isLoading: kpisLoading,
    isError: kpisError,
    error: kpisRequestError,
    refetch: refetchKpis,
  } = useQuery({
    queryKey: ['dashboard-kpis'],
    queryFn: () => dashboardApi.getKpis(),
    staleTime: 60_000,
  });

  const {
    data: metrics,
    isLoading: metricsLoading,
    isError: metricsError,
    error: metricsRequestError,
    refetch: refetchMetrics,
  } = useQuery({
    queryKey: ['finance-metrics'],
    queryFn: () => financeApi.getLevyMetrics(),
    staleTime: 60_000,
  });

  const isLoading = kpisLoading || metricsLoading;

  const excelAsOf = kpis?.contributions_as_of
    ? new Date(kpis.contributions_as_of).toLocaleDateString('en-KE', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      })
    : null;

  const KPI_CARDS = [
    {
      id: 'kpi-occupancy',
      label: 'Plot inventory',
      value: kpis ? `${kpis.inventory_occupied_rate.toFixed(1)}%` : '—',
      sub: kpis
        ? `${kpis.sold_plots} sold · ${kpis.resident_plots} residents · ${kpis.vacant_plots} vacant (${kpis.total_plots} total)`
        : 'Loading…',
      trend: kpis
        ? `${kpis.live_in_rate.toFixed(1)}% live-in · Excel ${excelAsOf ?? 'import'}`
        : 'From workbook',
      trendUp: true,
      icon: Building2,
      variant: 'hero',
      href: '/properties',
      color: 'primary',
    },
    {
      id: 'kpi-collection',
      label: 'Collection Rate',
      value: metrics ? `${metrics.collectionRate.toFixed(1)}%` : '—',
      sub: metrics
        ? `${fmtKesShort(metrics.totalCollected)} of ${fmtKesShort(metrics.totalBilled)} billed`
        : 'Loading…',
      trend: excelAsOf ? `Contributions as of ${excelAsOf}` : 'From levy records',
      trendUp: metrics ? metrics.collectionRate >= 70 : true,
      icon: TrendingUp,
      variant: 'normal',
      href: '/financial-management',
      color: 'warning',
    },
    {
      id: 'kpi-arrears',
      label: 'Total Arrears',
      value: metrics ? fmtKesShort(metrics.totalArrears) : '—',
      sub: metrics ? `${metrics.overduePlotCount} plots overdue` : 'Loading…',
      trend: metrics && metrics.totalArrears > 0 ? 'Review aging report' : 'No overdue plots',
      trendUp: metrics ? metrics.totalArrears === 0 : false,
      icon: AlertCircle,
      variant: 'normal',
      href: '/financial-management',
      color: 'danger',
    },
    {
      id: 'kpi-workorders',
      label: 'Open Work Orders',
      value: kpis ? String(kpis.open_work_orders) : '—',
      sub: kpis
        ? kpis.open_work_orders === 0
          ? 'No open work orders'
          : `${kpis.critical_work_orders} critical · ${kpis.high_priority_work_orders} high`
        : 'Loading…',
      trend: kpis && kpis.open_work_orders > 0 ? 'Maintenance queue' : 'All clear',
      trendUp: kpis ? kpis.open_work_orders === 0 : true,
      icon: Wrench,
      variant: 'normal',
      href: '/maintenance-work-orders',
      color: 'warning',
    },
    {
      id: 'kpi-leases',
      label: 'Expiring Leases',
      value: kpis ? String(kpis.leases_expiring_30d) : '—',
      sub:
        kpis && kpis.leases_expiring_30d > 0
          ? (kpis.expiring_lease_summary ?? 'Within 30 days')
          : 'None in next 30 days',
      trend: 'Active tenant leases',
      trendUp: kpis ? kpis.leases_expiring_30d === 0 : true,
      icon: FileText,
      variant: 'normal',
      href: '/properties',
      color: 'info',
    },
    {
      id: 'kpi-visitors',
      label: "Today's Visitors",
      value: kpis ? String(kpis.visitors_today) : '—',
      sub: kpis
        ? kpis.visitors_today === 0
          ? 'No registrations today'
          : `${kpis.visitors_checked_in} checked in · ${kpis.visitors_pending} pending`
        : 'Loading…',
      trend: 'Visitor registrations',
      trendUp: true,
      icon: ShieldCheck,
      variant: 'normal',
      href: '/security-portal',
      color: 'success',
    },
    {
      id: 'kpi-residents',
      label: 'Active Members',
      value: kpis ? String(kpis.active_members) : '—',
      sub: kpis
        ? `${kpis.resident_members} residents · ${kpis.non_resident_members} non-residents · ${kpis.active_tenants} tenants`
        : 'Loading…',
      trend: excelAsOf ? `Title holders · Excel ${excelAsOf}` : 'Member registry',
      trendUp: true,
      icon: Users,
      variant: 'normal',
      href: '/members',
      color: 'primary',
    },
  ];

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-36 w-full rounded-xl" />
        ))}
      </div>
    );
  }

  if (kpisError || metricsError) {
    const requestError =
      kpisRequestError instanceof Error
        ? kpisRequestError
        : metricsRequestError instanceof Error
          ? metricsRequestError
          : null;
    return (
      <Card className="p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <p className="font-semibold text-danger">Dashboard metrics unavailable</p>
            <p className="text-sm text-muted-foreground mt-1">
              {requestError?.message ?? 'One or more dashboard APIs failed.'}
            </p>
          </div>
          <button
            type="button"
            className="h-9 px-4 rounded-lg border border-border text-sm font-medium hover:bg-muted"
            onClick={() => {
              if (kpisError) void refetchKpis();
              if (metricsError) void refetchMetrics();
            }}
          >
            Retry
          </button>
        </div>
      </Card>
    );
  }

  return (
    <motion.div
      className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4"
      variants={containerVariants}
      initial="hidden"
      animate="visible"
    >
      {KPI_CARDS.map(card => {
        const Icon = card.icon;
        const colors = COLOR_CLASSES[card.color] ?? COLOR_CLASSES.primary;
        const isHero = card.variant === 'hero';

        return (
          <motion.div
            key={card.id}
            variants={cardVariants}
            whileHover={{ y: -3, boxShadow: '0 8px 30px rgba(1,50,32,0.12)' }}
            transition={{ type: 'spring', stiffness: 300, damping: 20 }}
            className={isHero ? 'lg:col-span-2' : ''}
          >
            <Link href={card.href} className="block h-full">
              <Card
                className="p-5 h-full cursor-pointer transition-colors hover:border-accent/30"
                style={
                  isHero
                    ? { borderLeft: '4px solid var(--primary)' }
                    : card.color === 'danger'
                      ? { borderLeft: '4px solid var(--danger)' }
                      : {}
                }
              >
                <div className="flex items-start justify-between mb-3">
                  <div
                    className="w-9 h-9 rounded-lg flex items-center justify-center border border-border"
                    style={{ backgroundColor: colors.bg }}
                  >
                    <Icon size={18} style={{ color: colors.iconColor }} />
                  </div>
                  <Badge
                    variant={card.trendUp ? 'success' : 'destructive'}
                    className="text-xs max-w-[55%] truncate"
                  >
                    {card.trend}
                  </Badge>
                </div>
                <p className="metric-label mb-1">{card.label}</p>
                <AnimatedStatValue value={card.value} isHero={isHero} />
                <p className="text-xs text-muted-foreground mt-1">{card.sub}</p>
              </Card>
            </Link>
          </motion.div>
        );
      })}
    </motion.div>
  );
}
