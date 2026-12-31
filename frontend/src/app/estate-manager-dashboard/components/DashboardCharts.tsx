/**
 * SilverBirch Estate Manager — Dashboard Charts
 * Live data from finance API
 */
'use client';
import React, { useState } from 'react';
import dynamic from 'next/dynamic';
import { useQuery } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import { Maximize2, Minimize2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { financeApi } from '@/lib/api/finance';

const LevyCollectionChart = dynamic(
  () => import('./LevyCollectionChart').then(mod => ({ default: mod.default })),
  {
    ssr: false,
    loading: () => (
      <div className="space-y-2 p-2">
        <Skeleton className="h-4 w-1/3" />
        <Skeleton className="h-[220px] w-full" />
      </div>
    ),
  }
);

const RevenueExpensesChart = dynamic(
  () => import('./RevenueExpensesChart').then(mod => ({ default: mod.default })),
  {
    ssr: false,
    loading: () => (
      <div className="space-y-2 p-2">
        <Skeleton className="h-4 w-1/3" />
        <Skeleton className="h-[220px] w-full" />
      </div>
    ),
  }
);

interface ExpandableChartProps {
  title: string;
  children: React.ReactNode;
  defaultExpanded?: boolean;
}

function ExpandableChartCard({ title, children, defaultExpanded = false }: ExpandableChartProps) {
  const [expanded, setExpanded] = useState(defaultExpanded);

  return (
    <motion.div
      layout
      transition={{ type: 'spring', stiffness: 200, damping: 25 }}
      className={expanded ? 'lg:col-span-2' : ''}
    >
      <Card className="overflow-hidden h-full">
        <CardHeader className="pb-2 flex flex-row items-center justify-between">
          <CardTitle className="text-base">{title}</CardTitle>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setExpanded(!expanded)}
            aria-label={expanded ? 'Collapse chart' : 'Expand chart'}
            className="h-7 w-7"
          >
            {expanded ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
          </Button>
        </CardHeader>
        <CardContent className="pt-0">
          <AnimatePresence mode="wait">
            <motion.div
              key={expanded ? 'expanded' : 'collapsed'}
              initial={{ opacity: 0, scaleY: 0.95 }}
              animate={{ opacity: 1, scaleY: 1 }}
              exit={{ opacity: 0, scaleY: 0.95 }}
              transition={{ duration: 0.25, ease: 'easeOut' }}
              style={{ transformOrigin: 'top' }}
            >
              {children}
            </motion.div>
          </AnimatePresence>
        </CardContent>
      </Card>
    </motion.div>
  );
}

export default function DashboardCharts() {
  const {
    data: metrics,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ['finance-metrics'],
    queryFn: () => financeApi.getLevyMetrics(),
    staleTime: 60_000,
  });

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Skeleton className="h-[280px] w-full" />
        <Skeleton className="h-[280px] w-full" />
      </div>
    );
  }

  if (isError) {
    return (
      <Card className="p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <p className="font-semibold text-danger">Financial charts unavailable</p>
            <p className="text-sm text-muted-foreground mt-1">
              {error instanceof Error ? error.message : 'The financial data API failed.'}
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={() => void refetch()}>
            Retry
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <motion.div layout className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <ExpandableChartCard title="Levy Collection Trend">
        <LevyCollectionChart data={metrics?.levyTrend ?? []} />
      </ExpandableChartCard>
      <ExpandableChartCard title="Revenue vs Expenses">
        <RevenueExpensesChart data={metrics?.monthlyRevenueExpenses ?? []} />
      </ExpandableChartCard>
    </motion.div>
  );
}
