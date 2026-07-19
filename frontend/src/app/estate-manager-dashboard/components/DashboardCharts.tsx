/**
 * SilverBirch Estate Manager — Dashboard Charts
 * Updated: Framer Motion chart expansion animations + shadcn/ui Card
 */
'use client';
import React, { useState } from 'react';
import dynamic from 'next/dynamic';
import { motion, AnimatePresence } from 'framer-motion';
import { Maximize2, Minimize2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import LevyCollectionChart from '@/app/estate-manager-dashboard/components/LevyCollectionChart';
import RevenueExpensesChart from '@/app/estate-manager-dashboard/components/RevenueExpensesChart';





// Dynamic imports for chart components (client-only)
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

// ─── Expandable Chart Card ────────────────────────────────────────────────────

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

// ─── Component ────────────────────────────────────────────────────────────────

export default function DashboardCharts() {
  return (
    <motion.div
      layout
      className="grid grid-cols-1 lg:grid-cols-2 gap-6"
    >
      <ExpandableChartCard title="Levy Collection Trend">
        <LevyCollectionChart />
      </ExpandableChartCard>
      <ExpandableChartCard title="Revenue vs Expenses">
        <RevenueExpensesChart />
      </ExpandableChartCard>
    </motion.div>
  );
}