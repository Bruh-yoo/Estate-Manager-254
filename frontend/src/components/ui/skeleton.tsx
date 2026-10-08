/**
 * shadcn/ui Skeleton — animated loading placeholder
 * Used for KPI cards, tables, and chart loading states
 * Matches dark luminous green theme
 */
import { cn } from '@/lib/utils';

function Skeleton({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn('animate-pulse rounded-md bg-[var(--bg-card-hover)]', className)}
      {...props}
    />
  );
}

export { Skeleton };
