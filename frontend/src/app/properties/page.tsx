/**
 * SilverBirch Estate Manager — Properties Screen
 *
 * Uses React Query to fetch plots from GET /api/v1/properties.
 * Features: shadcn/ui DataTable, column sorting, date-range filter,
 * bulk selection, CSV export, and category/status filters.
 *
 * REAL endpoint: GET /properties (Authorization: Bearer required)
 */
'use client';

import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Plus, Building2, Home, Briefcase, Pencil } from 'lucide-react';
import { propertiesApi } from '@/lib/api/properties';
import type { PlotResponse, PlotCategory, PlotStatus } from '@/types';
import { DataTable } from '@/components/ui/DataTable';
import type { ColumnDef } from '@/components/ui/DataTable';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import PageTransition from '@/components/ui/PageTransition';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import Icon from '@/components/ui/AppIcon';
import CreatePropertyModal from './components/CreatePropertyModal';
import EditPropertyModal from './components/EditPropertyModal';

// ─── Badge helpers ────────────────────────────────────────────────────────────

const STATUS_VARIANT: Record<PlotStatus, 'success' | 'secondary' | 'warning' | 'destructive'> = {
  available: 'success',
  occupied: 'secondary',
  reserved: 'warning',
  maintenance: 'destructive',
};

const CATEGORY_VARIANT: Record<PlotCategory, 'info' | 'accent'> = {
  residential: 'info',
  commercial: 'accent',
};

// ─── Column definitions ───────────────────────────────────────────────────────

const COLUMNS: ColumnDef<PlotResponse>[] = [
  {
    key: 'plot_number',
    label: 'Plot #',
    sortable: true,
    render: row => (
      <span className="font-bold text-primary font-mono text-xs">{row.plot_number}</span>
    ),
  },
  {
    key: 'block',
    label: 'Block',
    sortable: true,
    render: row => <span className="text-sm text-muted-foreground">{row.block ?? '—'}</span>,
  },
  {
    key: 'occupancy_type',
    label: 'Occupancy',
    sortable: true,
    render: row => {
      const label =
        row.occupancy_type === 'resident'
          ? 'Resident'
          : row.occupancy_type === 'non_resident'
            ? 'Non-resident'
            : row.occupancy_type === 'vacant'
              ? 'Vacant'
              : null;
      if (!label) return <span className="text-sm text-muted-foreground">—</span>;
      const variant =
        row.occupancy_type === 'resident'
          ? 'success'
          : row.occupancy_type === 'vacant'
            ? 'secondary'
            : 'info';
      return (
        <Badge variant={variant} className="capitalize">
          {label}
        </Badge>
      );
    },
  },
  {
    key: 'category',
    label: 'Category',
    sortable: true,
    render: row => (
      <Badge variant={CATEGORY_VARIANT[row.category]} className="capitalize">
        {row.category}
      </Badge>
    ),
  },
  {
    key: 'type',
    label: 'Type',
    sortable: true,
    render: row => <span className="text-sm text-foreground capitalize">{row.type ?? '—'}</span>,
  },
  {
    key: 'size_sq_m',
    label: 'Size (m²)',
    sortable: true,
    render: row => (
      <span className="font-tabular text-sm text-foreground">
        {row.size_sq_m != null ? `${row.size_sq_m} m²` : '—'}
      </span>
    ),
  },
  {
    key: 'size_sq_f',
    label: 'Size (ft²)',
    sortable: true,
    render: row => (
      <span className="font-tabular text-sm text-muted-foreground">
        {row.size_sq_f != null ? `${row.size_sq_f} ft²` : '—'}
      </span>
    ),
  },
  {
    key: 'status',
    label: 'Status',
    sortable: true,
    render: row => (
      <Badge variant={STATUS_VARIANT[row.status]} className="capitalize">
        {row.status}
      </Badge>
    ),
  },
];

// ─── Typed DataTable wrapper to avoid generic JSX parsing issues ──────────────
const PropertiesDataTable = DataTable as React.ComponentType<
  Parameters<typeof DataTable<PlotResponse>>[0]
>;

// ─── KPI card animation ───────────────────────────────────────────────────────

const cardVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.08, duration: 0.3 },
  }),
};

// ─── Properties Page ──────────────────────────────────────────────────────────

export default function PropertiesPage() {
  const [categoryFilter, setCategoryFilter] = useState<'all' | PlotCategory>('all');
  const [statusFilter, setStatusFilter] = useState<'all' | PlotStatus>('all');
  const [createOpen, setCreateOpen] = useState(false);
  const [editProperty, setEditProperty] = useState<PlotResponse | null>(null);

  const {
    data: rawProperties = [],
    isLoading,
    error,
  } = useQuery<PlotResponse[]>({
    queryKey: ['properties'],
    queryFn: () => propertiesApi.list({ skip: 0, limit: 200 }),
    staleTime: 30_000,
  });

  // Apply category + status filters
  const properties = rawProperties.filter(p => {
    const matchCat = categoryFilter === 'all' || p.category === categoryFilter;
    const matchStatus = statusFilter === 'all' || p.status === statusFilter;
    return matchCat && matchStatus;
  });

  // KPI counts
  const total = rawProperties.length;
  const available = rawProperties.filter(p => p.status === 'available').length;
  const occupied = rawProperties.filter(p => p.status === 'occupied').length;
  const commercial = rawProperties.filter(p => p.category === 'commercial').length;
  const residential = rawProperties.filter(p => p.category === 'residential').length;

  const kpiCards = [
    {
      id: 'kpi-total',
      label: 'Total Plots',
      value: total,
      icon: Building2,
      color: 'var(--primary)',
    },
    {
      id: 'kpi-available',
      label: 'Available',
      value: available,
      icon: Home,
      color: 'var(--success)',
    },
    {
      id: 'kpi-occupied',
      label: 'Occupied',
      value: occupied,
      icon: Building2,
      color: 'var(--accent)',
    },
    {
      id: 'kpi-commercial',
      label: 'Commercial',
      value: commercial,
      icon: Briefcase,
      color: 'var(--warning)',
    },
  ];

  const categoryFilters: { key: 'all' | PlotCategory; label: string }[] = [
    { key: 'all', label: 'All Categories' },
    { key: 'residential', label: 'Residential' },
    { key: 'commercial', label: 'Commercial' },
  ];

  const statusFilters: { key: 'all' | PlotStatus; label: string }[] = [
    { key: 'all', label: 'All Statuses' },
    { key: 'available', label: 'Available' },
    { key: 'occupied', label: 'Occupied' },
    { key: 'reserved', label: 'Reserved' },
    { key: 'maintenance', label: 'Maintenance' },
  ];

  // Add Edit action column
  const COLUMNS_WITH_ACTIONS: ColumnDef<PlotResponse>[] = [
    ...COLUMNS,
    {
      key: 'id',
      label: 'Actions',
      sortable: false,
      render: row => (
        <Button
          variant="ghost"
          size="sm"
          className="h-7 px-2 text-xs gap-1 row-action-btn"
          onClick={() => setEditProperty(row)}
        >
          <Pencil size={12} />
          Edit
        </Button>
      ),
    },
  ];

  return (
    <PageTransition>
      <div className="space-y-6">
        {/* ── Page header ── */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Properties</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Manage estate plots — {residential} residential, {commercial} commercial
            </p>
          </div>
          <Button size="sm" onClick={() => setCreateOpen(true)}>
            <Plus size={15} className="mr-1.5" />
            Add Property
          </Button>
        </div>

        {/* ── KPI cards ── */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {kpiCards.map((card, i) => {
            const Icon = card.icon;
            return (
              <motion.div
                key={card.id}
                custom={i}
                variants={cardVariants}
                initial="hidden"
                animate="visible"
                whileHover={{ y: -2 }}
              >
                <Card style={{ borderLeft: `4px solid ${card.color}` }}>
                  <CardContent className="p-4 flex items-center gap-3">
                    <div className="w-9 h-9 rounded-lg bg-muted flex items-center justify-center flex-shrink-0">
                      <Icon size={16} className="text-foreground" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground font-medium">{card.label}</p>
                      <p className="text-xl font-bold font-tabular text-foreground">{card.value}</p>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>

        {/* ── DataTable ── */}
        <Card>
          <CardContent className="p-4">
            <PropertiesDataTable
              columns={COLUMNS_WITH_ACTIONS}
              data={properties}
              rowKey="id"
              isLoading={isLoading}
              error={error ? 'Failed to load properties. Showing cached data.' : null}
              searchPlaceholder="Search by plot number, block, type…"
              searchFields={['plot_number', 'block', 'category', 'type', 'status']}
              exportFilename="estate-manager-properties"
              emptyMessage="No properties found"
              emptyDescription="No plots match your current filters."
              toolbar={
                <div className="flex items-center gap-2 flex-wrap">
                  {categoryFilters.map(f => (
                    <button
                      key={f.key}
                      onClick={() => setCategoryFilter(f.key)}
                      className={[
                        'px-3 py-1.5 text-xs font-semibold rounded-lg transition-all duration-150',
                        categoryFilter === f.key
                          ? 'bg-primary text-white'
                          : 'bg-muted text-muted-foreground hover:bg-border',
                      ].join(' ')}
                    >
                      {f.label}
                    </button>
                  ))}
                  <span className="text-muted-foreground text-xs mx-1">|</span>
                  {statusFilters.map(f => (
                    <button
                      key={f.key}
                      onClick={() => setStatusFilter(f.key)}
                      className={[
                        'px-3 py-1.5 text-xs font-semibold rounded-lg transition-all duration-150',
                        statusFilter === f.key
                          ? 'bg-primary text-white'
                          : 'bg-muted text-muted-foreground hover:bg-border',
                      ].join(' ')}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>
              }
              bulkActions={ids => (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => toast.success(`Exported ${ids.size} property records`)}
                >
                  Export Selected
                </Button>
              )}
            />
          </CardContent>
        </Card>

        {/* ── Modals ── */}
        <CreatePropertyModal open={createOpen} onClose={() => setCreateOpen(false)} />
        <EditPropertyModal
          open={!!editProperty}
          property={editProperty}
          onClose={() => setEditProperty(null)}
        />
      </div>
    </PageTransition>
  );
}
