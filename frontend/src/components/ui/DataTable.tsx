/**
 * SilverBirch Estate Manager — Shared DataTable Component
 *
 * Provides a reusable table with:
 *  - Column sorting (click header to toggle asc/desc)
 *  - Date-range filtering (from/to date inputs)
 *  - Bulk row selection with select-all checkbox
 *  - CSV export of visible or selected rows
 *  - Loading skeleton and empty states
 *
 * Usage: import DataTable and pass columns + data + optional config.
 */
'use client';

import React, { useState, useMemo, useCallback } from 'react';
import {
  ChevronUp,
  ChevronDown,
  ChevronsUpDown,
  Download,
  Search,
  Calendar,
  X,
} from 'lucide-react';
import { format, isWithinInterval, parseISO, isValid } from 'date-fns';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Skeleton } from '@/components/ui/skeleton';
import { cn } from '@/lib/utils';

// ─── Column Definition ────────────────────────────────────────────────────────

export interface ColumnDef<T> {
  /** Unique key matching a field in T (or a custom id) */
  key: string;
  /** Column header label */
  label: string;
  /** Whether this column is sortable */
  sortable?: boolean;
  /**
   * Optional date field key used for date-range filtering.
   * If provided, this column participates in date-range filter.
   */
  dateField?: boolean;
  /** Custom cell renderer */
  render?: (row: T) => React.ReactNode;
  /** CSS class for the cell */
  cellClass?: string;
  /** CSS class for the header */
  headerClass?: string;
}

// ─── DataTable Props ──────────────────────────────────────────────────────────

export interface DataTableProps<T> {
  /** Column definitions */
  columns: ColumnDef<T>[];
  /** Row data */
  data: T[];
  /** Unique row identifier field */
  rowKey: keyof T;
  /** Whether data is loading (shows skeleton) */
  isLoading?: boolean;
  /** Error message to display */
  error?: string | null;
  /** Placeholder for search input */
  searchPlaceholder?: string;
  /** Fields to search across (defaults to all string fields) */
  searchFields?: (keyof T)[];
  /**
   * Date field key used for date-range filtering.
   * Must be a string field containing ISO date strings.
   */
  dateField?: keyof T;
  /** Filename prefix for CSV export (without .csv) */
  exportFilename?: string;
  /** Extra toolbar content (e.g. status filter buttons) */
  toolbar?: React.ReactNode;
  /** Extra actions for bulk selection bar */
  bulkActions?: (selectedIds: Set<string | number>) => React.ReactNode;
  /** Called when selection changes */
  onSelectionChange?: (selectedIds: Set<string | number>) => void;
  /** Empty state message */
  emptyMessage?: string;
  /** Empty state description */
  emptyDescription?: string;
}

// ─── Sort State ───────────────────────────────────────────────────────────────

type SortDir = 'asc' | 'desc' | null;

interface SortState {
  key: string;
  dir: SortDir;
}

// ─── CSV Export Helper ────────────────────────────────────────────────────────

function exportToCSV<T>(rows: T[], columns: ColumnDef<T>[], filename: string) {
  // Only export columns that don't have a custom render (or use key as fallback)
  const exportCols = columns.filter(c => c.key !== '__select__');
  const header = exportCols.map(c => `"${c.label}"`).join(',');
  const body = rows
    .map(row =>
      exportCols
        .map(col => {
          const val = row[col.key as keyof T];
          const str = val === null || val === undefined ? '' : String(val);
          return `"${str.replace(/"/g, '""')}"`;
        })
        .join(',')
    )
    .join('\n');

  const csv = `${header}\n${body}`;
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${filename}-${format(new Date(), 'yyyy-MM-dd')}.csv`;
  link.click();
  URL.revokeObjectURL(url);
}

// ─── Sort Icon ────────────────────────────────────────────────────────────────

function SortIcon({ dir }: { dir: SortDir }) {
  if (dir === 'asc') return <ChevronUp size={13} className="ml-1 inline-block text-primary" />;
  if (dir === 'desc') return <ChevronDown size={13} className="ml-1 inline-block text-primary" />;
  return <ChevronsUpDown size={13} className="ml-1 inline-block text-muted-foreground/50" />;
}

// ─── DataTable Component ──────────────────────────────────────────────────────

export function DataTable<T extends object>({
  columns,
  data,
  rowKey,
  isLoading = false,
  error = null,
  searchPlaceholder = 'Search…',
  searchFields,
  dateField,
  exportFilename = 'export',
  toolbar,
  bulkActions,
  onSelectionChange,
  emptyMessage = 'No records found',
  emptyDescription = 'Try adjusting your search or filter criteria.',
}: DataTableProps<T>) {
  // ── Local state ──────────────────────────────────────────────────────────
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState<SortState>({ key: '', dir: null });
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [selected, setSelected] = useState<Set<string | number>>(new Set());

  // ── Derived: fields to search ────────────────────────────────────────────
  const fieldsToSearch = useMemo<(keyof T)[]>(() => {
    if (searchFields) return searchFields;
    // Auto-detect string fields from first row
    if (data.length === 0) return [];
    const firstRow = data[0] as unknown as Record<string, unknown>;
    return Object.keys(firstRow).filter(k => typeof firstRow[k] === 'string') as (keyof T)[];
  }, [searchFields, data]);

  // ── Filtered + sorted data ───────────────────────────────────────────────
  const processed = useMemo(() => {
    let rows = [...data];

    // 1. Text search
    if (search.trim()) {
      const q = search.toLowerCase();
      rows = rows.filter(row =>
        fieldsToSearch.some(f =>
          String(row[f] ?? '')
            .toLowerCase()
            .includes(q)
        )
      );
    }

    // 2. Date-range filter
    if (dateField && (dateFrom || dateTo)) {
      rows = rows.filter(row => {
        const rawDate = row[dateField];
        if (!rawDate) return false;
        const d = parseISO(String(rawDate));
        if (!isValid(d)) return false;
        if (dateFrom && dateTo) {
          return isWithinInterval(d, {
            start: parseISO(dateFrom),
            end: parseISO(dateTo),
          });
        }
        if (dateFrom) return d >= parseISO(dateFrom);
        if (dateTo) return d <= parseISO(dateTo);
        return true;
      });
    }

    // 3. Sort
    if (sort.key && sort.dir) {
      rows.sort((a, b) => {
        const av = a[sort.key as keyof T] ?? '';
        const bv = b[sort.key as keyof T] ?? '';
        const cmp = String(av).localeCompare(String(bv), undefined, { numeric: true });
        return sort.dir === 'asc' ? cmp : -cmp;
      });
    }

    return rows;
  }, [data, search, fieldsToSearch, dateField, dateFrom, dateTo, sort]);

  // ── Sort toggle ──────────────────────────────────────────────────────────
  const toggleSort = useCallback((key: string) => {
    setSort(prev => {
      if (prev.key !== key) return { key, dir: 'asc' };
      if (prev.dir === 'asc') return { key, dir: 'desc' };
      return { key: '', dir: null };
    });
  }, []);

  // ── Selection helpers ────────────────────────────────────────────────────
  const toggleRow = useCallback(
    (id: string | number) => {
      setSelected(prev => {
        const next = new Set(prev);
        if (next.has(id)) next.delete(id);
        else next.add(id);
        onSelectionChange?.(next);
        return next;
      });
    },
    [onSelectionChange]
  );

  const toggleAll = useCallback(() => {
    setSelected(prev => {
      const allIds = processed.map(r => r[rowKey] as string | number);
      const next =
        prev.size === processed.length
          ? new Set<string | number>()
          : new Set<string | number>(allIds);
      onSelectionChange?.(next);
      return next;
    });
  }, [processed, rowKey, onSelectionChange]);

  const clearSelection = () => {
    setSelected(new Set());
    onSelectionChange?.(new Set());
  };

  // ── CSV export ───────────────────────────────────────────────────────────
  const handleExport = () => {
    if (typeof window === 'undefined') return;
    const rows =
      selected.size > 0
        ? processed.filter(r => selected.has(r[rowKey] as string | number))
        : processed;
    exportToCSV(rows, columns, exportFilename);
  };

  // ── Render ───────────────────────────────────────────────────────────────
  const allSelected = processed.length > 0 && selected.size === processed.length;
  const someSelected = selected.size > 0 && selected.size < processed.length;

  return (
    <div className="space-y-3">
      {/* ── Toolbar ── */}
      <div className="flex flex-col gap-3">
        {/* Search + date range + export */}
        <div className="flex flex-col sm:flex-row gap-2 items-start sm:items-center">
          {/* Search */}
          <div className="relative flex-1 min-w-0">
            <Search
              size={14}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
            />
            <Input
              type="search"
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder={searchPlaceholder}
              className="pl-9 h-9 text-sm"
            />
          </div>

          {/* Date range filter (shown only when dateField is provided) */}
          {dateField && (
            <div className="flex items-center gap-1.5 flex-shrink-0">
              <Calendar size={14} className="text-muted-foreground" />
              <Input
                type="date"
                value={dateFrom}
                onChange={e => setDateFrom(e.target.value)}
                className="h-9 text-sm w-36"
                aria-label="Date from"
              />
              <span className="text-muted-foreground text-xs">–</span>
              <Input
                type="date"
                value={dateTo}
                onChange={e => setDateTo(e.target.value)}
                className="h-9 text-sm w-36"
                aria-label="Date to"
              />
              {(dateFrom || dateTo) && (
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-9 w-9"
                  onClick={() => {
                    setDateFrom('');
                    setDateTo('');
                  }}
                  aria-label="Clear date filter"
                >
                  <X size={14} />
                </Button>
              )}
            </div>
          )}

          {/* Export button */}
          <Button variant="outline" size="sm" onClick={handleExport} className="h-9 flex-shrink-0">
            <Download size={14} className="mr-1.5" />
            {selected.size > 0 ? `Export ${selected.size} rows` : 'Export CSV'}
          </Button>
        </div>

        {/* Extra toolbar (status filters, etc.) */}
        {toolbar && <div>{toolbar}</div>}
      </div>

      {/* ── Bulk selection bar ── */}
      {selected.size > 0 && (
        <div className="flex items-center gap-3 px-4 py-2.5 bg-primary/5 border border-primary/20 rounded-xl text-sm">
          <span className="font-semibold text-primary">
            {selected.size} row{selected.size !== 1 ? 's' : ''} selected
          </span>
          <div className="flex items-center gap-2 ml-auto">
            {bulkActions?.(selected)}
            <Button variant="ghost" size="sm" onClick={clearSelection}>
              Clear selection
            </Button>
          </div>
        </div>
      )}

      {/* ── Table ── */}
      <div className="rounded-xl border border-border overflow-hidden bg-card">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50 hover:bg-muted/50">
              {/* Select-all checkbox */}
              <TableHead className="w-10 pr-0">
                <input
                  type="checkbox"
                  checked={allSelected}
                  ref={el => {
                    if (el) el.indeterminate = someSelected;
                  }}
                  onChange={toggleAll}
                  className="w-4 h-4 rounded accent-primary cursor-pointer"
                  aria-label="Select all rows"
                />
              </TableHead>

              {columns.map(col => (
                <TableHead
                  key={col.key}
                  className={cn(
                    col.sortable && 'cursor-pointer select-none hover:text-foreground',
                    col.headerClass
                  )}
                  onClick={col.sortable ? () => toggleSort(col.key) : undefined}
                  aria-sort={
                    sort.key === col.key
                      ? sort.dir === 'asc'
                        ? 'ascending'
                        : 'descending'
                      : undefined
                  }
                >
                  {col.label}
                  {col.sortable && <SortIcon dir={sort.key === col.key ? sort.dir : null} />}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>

          <TableBody>
            {/* Loading skeleton */}
            {isLoading &&
              Array.from({ length: 6 }).map((_, i) => (
                <TableRow key={`skel-${i}`}>
                  <TableCell>
                    <Skeleton className="h-4 w-4 rounded" />
                  </TableCell>
                  {columns.map(col => (
                    <TableCell key={col.key}>
                      <Skeleton className="h-4 w-full rounded" />
                    </TableCell>
                  ))}
                </TableRow>
              ))}

            {/* Error state */}
            {!isLoading && error && (
              <TableRow>
                <TableCell colSpan={columns.length + 1} className="text-center py-12">
                  <p className="text-danger font-semibold">Failed to load data</p>
                  <p className="text-muted-foreground text-sm mt-1">{error}</p>
                </TableCell>
              </TableRow>
            )}

            {/* Empty state */}
            {!isLoading && !error && processed.length === 0 && (
              <TableRow>
                <TableCell colSpan={columns.length + 1} className="text-center py-12">
                  <p className="font-semibold text-foreground">{emptyMessage}</p>
                  <p className="text-muted-foreground text-sm mt-1">{emptyDescription}</p>
                </TableCell>
              </TableRow>
            )}

            {/* Data rows */}
            {!isLoading &&
              !error &&
              processed.map(row => {
                const id = row[rowKey] as string | number;
                const isSelected = selected.has(id);
                return (
                  <TableRow
                    key={String(id)}
                    data-state={isSelected ? 'selected' : undefined}
                    className={cn(isSelected && 'bg-primary/5')}
                  >
                    <TableCell className="pr-0">
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onChange={() => toggleRow(id)}
                        className="w-4 h-4 rounded accent-primary cursor-pointer"
                        aria-label={`Select row ${String(id)}`}
                      />
                    </TableCell>
                    {columns.map(col => (
                      <TableCell key={col.key} className={col.cellClass}>
                        {col.render ? col.render(row) : String(row[col.key as keyof T] ?? '—')}
                      </TableCell>
                    ))}
                  </TableRow>
                );
              })}
          </TableBody>
        </Table>

        {/* Row count footer */}
        {!isLoading && !error && processed.length > 0 && (
          <div className="px-4 py-2.5 border-t border-border bg-muted/30 text-xs text-muted-foreground flex items-center justify-between">
            <span>
              Showing {processed.length} of {data.length} record{data.length !== 1 ? 's' : ''}
            </span>
            {selected.size > 0 && (
              <span className="text-primary font-semibold">{selected.size} selected</span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
