/**
 * shadcn/ui Badge — Estate Manager themed status badges
 * Dark luminous green theme with WCAG AA compliant contrast
 */
import * as React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const badgeVariants = cva(
  'inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2',
  {
    variants: {
      variant: {
        default: 'bg-[var(--bg-elevated)] text-[var(--text-primary)]',
        secondary: 'bg-[var(--bg-card-hover)] text-[var(--text-secondary)]',
        destructive: 'bg-[var(--danger)]/20 text-[var(--danger)] border border-[var(--danger)]/30',
        outline: 'text-[var(--text-primary)] border border-[var(--border-strong)]',
        success: 'bg-[var(--success)]/20 text-[var(--success)] border border-[var(--success)]/30',
        warning: 'bg-[var(--warning)]/20 text-[var(--warning)] border border-[var(--warning)]/30',
        info: 'bg-[var(--info)]/20 text-[var(--info)] border border-[var(--info)]/30',
        accent: 'bg-[var(--accent)]/20 text-[var(--accent)] border border-[var(--accent)]/30',
        muted: 'bg-[var(--bg-surface)] text-[var(--text-muted)]',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
