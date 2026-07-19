'use client';
import React, { useState, useMemo } from 'react';
import { Plus, Search, Filter, Download, Wrench } from 'lucide-react';
import { MOCK_WORK_ORDERS } from '@/constants/mockData';
import type { WorkOrderStatus, WorkOrderPriority } from '@/types';
import StatusBadge from '@/components/ui/StatusBadge';
import EmptyState from '@/components/ui/EmptyState';
import { toast } from 'sonner';
import WorkOrderDetailModal from './WorkOrderDetailModal';
import CreateWorkOrderModal from './CreateWorkOrderModal';
import type { WorkOrder } from '@/types';

const STATUS_PIPELINE: { key: 'all' | WorkOrderStatus; label: string; count?: number }[] = [
  { key: 'all', label: 'All' },
  { key: 'new', label: 'New' },
  { key: 'assigned', label: 'Assigned' },
  { key: 'in_progress', label: 'In Progress' },
  { key: 'pending_approval', label: 'Pending Approval' },
  { key: 'closed', label: 'Closed' },
];

const PRIORITY_FILTERS: { key: 'all' | WorkOrderPriority; label: string }[] = [
  { key: 'all', label: 'All Priorities' },
  { key: 'critical', label: 'Critical' },
  { key: 'high', label: 'High' },
  { key: 'medium', label: 'Medium' },
  { key: 'low', label: 'Low' },
];

const CATEGORY_COLORS: Record<string, string> = {
  'Plumbing': 'bg-blue-50 text-blue-700',
  'Electrical': 'bg-yellow-50 text-yellow-700',
  'HVAC': 'bg-cyan-50 text-cyan-700',
  'Landscaping': 'bg-green-50 text-green-700',
  'Painting': 'bg-purple-50 text-purple-700',
  'General Maintenance': 'bg-gray-100 text-gray-700',
};

export default function MaintenanceContent() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | WorkOrderStatus>('all');
  const [priorityFilter, setPriorityFilter] = useState<'all' | WorkOrderPriority>('all');
  const [selectedWO, setSelectedWO] = useState<WorkOrder | null>(null);
  const [createModal, setCreateModal] = useState(false);
  const [selectedRows, setSelectedRows] = useState<Set<string>>(new Set());

  const filtered = useMemo(() => {
    return MOCK_WORK_ORDERS.filter((wo) => {
      const matchSearch =
        wo.woNumber.toLowerCase().includes(search.toLowerCase()) ||
        wo.unitNumber.toLowerCase().includes(search.toLowerCase()) ||
        wo.description.toLowerCase().includes(search.toLowerCase()) ||
        (wo.assignedTo ?? '').toLowerCase().includes(search.toLowerCase());
      const matchStatus = statusFilter === 'all' || wo.status === statusFilter;
      const matchPriority = priorityFilter === 'all' || wo.priority === priorityFilter;
      return matchSearch && matchStatus && matchPriority;
    });
  }, [search, statusFilter, priorityFilter]);

  const statusCounts = useMemo(() => {
    const counts: Record<string, number> = { all: MOCK_WORK_ORDERS.length };
    MOCK_WORK_ORDERS.forEach((wo) => {
      counts[wo.status] = (counts[wo.status] ?? 0) + 1;
    });
    return counts;
  }, []);

  const toggleRow = (id: string) => {
    const next = new Set(selectedRows);
    if (next.has(id)) next.delete(id); else next.add(id);
    setSelectedRows(next);
  };

  const totalOpenCost = MOCK_WORK_ORDERS
    .filter((wo) => wo.status !== 'closed' && wo.status !== 'cancelled')
    .reduce((s, wo) => s + wo.estimatedCost, 0);

  return (
    <div className="space-y-5 fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Maintenance &amp; Work Orders</h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            {MOCK_WORK_ORDERS.filter((wo) => wo.status !== 'closed').length} open orders · R{totalOpenCost.toLocaleString()} estimated cost
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => toast.success('Work order report exported')} className="btn-ghost border border-border text-sm">
            <Download size={15} /> Export
          </button>
          <button onClick={() => setCreateModal(true)} className="btn-primary text-sm">
            <Plus size={15} /> New Work Order
          </button>
        </div>
      </div>

      {/* Summary KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 xl:grid-cols-4 2xl:grid-cols-4 gap-3">
        {[
          { id: 'wo-critical', label: 'Critical', count: MOCK_WORK_ORDERS.filter((w) => w.priority === 'critical' && w.status !== 'closed').length, color: 'text-danger bg-red-50 border-red-100' },
          { id: 'wo-high', label: 'High Priority', count: MOCK_WORK_ORDERS.filter((w) => w.priority === 'high' && w.status !== 'closed').length, color: 'text-warning bg-amber-50 border-amber-100' },
          { id: 'wo-inprog', label: 'In Progress', count: MOCK_WORK_ORDERS.filter((w) => w.status === 'in_progress').length, color: 'text-primary bg-blue-50 border-blue-100' },
          { id: 'wo-approval', label: 'Pending Approval', count: MOCK_WORK_ORDERS.filter((w) => w.status === 'pending_approval').length, color: 'text-accent bg-orange-50 border-orange-100' },
        ].map((kpi) => (
          <div key={kpi.id} className={`card-base p-4 border ${kpi.color}`}>
            <p className="text-2xl font-bold font-tabular text-foreground">{kpi.count}</p>
            <p className="text-xs font-semibold text-muted-foreground mt-0.5">{kpi.label}</p>
          </div>
        ))}
      </div>

      {/* Status pipeline filter */}
      <div className="card-base p-4">
        <div className="flex flex-col lg:flex-row gap-3">
          <div className="relative flex-1">
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search WO number, unit, description, contractor…"
              className="input-field pl-9"
            />
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <Filter size={15} className="text-muted-foreground flex-shrink-0" />
            {STATUS_PIPELINE.map((s) => (
              <button
                key={`sp-${s.key}`}
                onClick={() => setStatusFilter(s.key)}
                className={[
                  'px-3 py-1.5 text-xs font-semibold rounded-lg transition-all duration-150 flex items-center gap-1.5',
                  statusFilter === s.key ? 'bg-primary text-white' : 'bg-muted text-muted-foreground hover:bg-border',
                ].join(' ')}
              >
                {s.label}
                {statusCounts[s.key] > 0 && (
                  <span className={`text-xs font-bold px-1.5 py-0.5 rounded-full ${statusFilter === s.key ? 'bg-white/20 text-white' : 'bg-border text-muted-foreground'}`}>
                    {statusCounts[s.key]}
                  </span>
                )}
              </button>
            ))}
            <select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value as 'all' | WorkOrderPriority)}
              className="text-xs font-semibold bg-muted text-muted-foreground rounded-lg px-3 py-1.5 border-0 focus:outline-none focus:ring-2 focus:ring-ring/30 cursor-pointer"
            >
              {PRIORITY_FILTERS.map((p) => (
                <option key={`pf-${p.key}`} value={p.key}>{p.label}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Bulk action bar */}
      {selectedRows.size > 0 && (
        <div className="flex items-center gap-3 px-4 py-3 bg-primary/5 border border-primary/20 rounded-xl slide-up">
          <span className="text-sm font-semibold text-primary">{selectedRows.size} work order{selectedRows.size > 1 ? 's' : ''} selected</span>
          <div className="flex items-center gap-2 ml-auto">
            <button className="btn-ghost text-xs border border-border" onClick={() => toast.success(`Assigned ${selectedRows.size} work orders`)}>Bulk Assign</button>
            <button className="btn-ghost text-xs" onClick={() => setSelectedRows(new Set())}>Clear</button>
          </div>
        </div>
      )}

      {/* Work orders table */}
      <div className="card-base overflow-hidden">
        <div className="overflow-x-auto scrollbar-thin">
          <table className="w-full text-sm min-w-[1000px]">
            <thead>
              <tr className="border-b border-border bg-muted/50">
                <th className="w-10 px-4 py-3">
                  <input type="checkbox" className="w-4 h-4 rounded accent-primary" onChange={() => {
                    if (selectedRows.size === filtered.length) setSelectedRows(new Set());
                    else setSelectedRows(new Set(filtered.map((w) => w.id)));
                  }} checked={selectedRows.size === filtered.length && filtered.length > 0} />
                </th>
                {['WO Number', 'Unit', 'Category', 'Description', 'Priority', 'Assigned To', 'Status', 'Target Date', 'Est. Cost', 'Actions'].map((h) => (
                  <th key={`wth-${h}`} className="px-4 py-3 text-left text-xs font-semibold text-muted-foreground uppercase tracking-wider whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={11}>
                    <EmptyState
                      icon={Wrench}
                      title="No work orders found"
                      description="No work orders match your current filters. Create a new work order or adjust your search criteria."
                      action={{ label: 'Create Work Order', onClick: () => setCreateModal(true) }}
                    />
                  </td>
                </tr>
              ) : (
                filtered.map((wo) => (
                  <tr
                    key={wo.id}
                    className={`hover:bg-muted/40 transition-colors group ${selectedRows.has(wo.id) ? 'bg-primary/5' : ''} ${wo.priority === 'critical' ? 'border-l-2 border-l-danger' : ''}`}
                  >
                    <td className="px-4 py-3">
                      <input type="checkbox" checked={selectedRows.has(wo.id)} onChange={() => toggleRow(wo.id)} className="w-4 h-4 rounded accent-primary" />
                    </td>
                    <td className="px-4 py-3 font-bold text-primary font-tabular whitespace-nowrap">{wo.woNumber}</td>
                    <td className="px-4 py-3 font-semibold text-foreground">{wo.unitNumber}</td>
                    <td className="px-4 py-3">
                      <span className={`status-badge text-xs ${CATEGORY_COLORS[wo.category] ?? 'bg-muted text-muted-foreground'}`}>
                        {wo.category}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground max-w-[200px]">
                      <p className="truncate text-sm">{wo.description}</p>
                      <p className="text-xs text-muted-foreground/70 mt-0.5">By: {wo.reportedBy}</p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge type="priority" value={wo.priority} />
                    </td>
                    <td className="px-4 py-3">
                      {wo.assignedTo ? (
                        <div>
                          <p className="text-sm font-semibold text-foreground">{wo.assignedTo}</p>
                          <p className="text-xs text-muted-foreground">{wo.contractorCompany}</p>
                        </div>
                      ) : (
                        <span className="text-xs text-muted-foreground italic">Unassigned</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge type="workorder" value={wo.status} />
                    </td>
                    <td className="px-4 py-3 font-tabular text-sm text-muted-foreground whitespace-nowrap">
                      {wo.targetDate}
                    </td>
                    <td className="px-4 py-3 font-tabular font-semibold text-foreground whitespace-nowrap">
                      R{wo.estimatedCost.toLocaleString()}
                      {wo.actualCost && wo.actualCost !== wo.estimatedCost && (
                        <p className="text-xs text-muted-foreground">Actual: R{wo.actualCost.toLocaleString()}</p>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <button
                        onClick={() => setSelectedWO(wo)}
                        className="row-action-btn px-3 py-1.5 text-xs font-semibold bg-primary/10 text-primary rounded-lg hover:bg-primary/20 transition-colors"
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <div className="flex items-center justify-between px-4 py-3 border-t border-border bg-muted/30">
          <span className="text-xs text-muted-foreground">Showing {filtered.length} of {MOCK_WORK_ORDERS.length} work orders</span>
          <span className="text-xs font-semibold text-muted-foreground">
            Total estimated: <span className="font-bold font-tabular text-foreground">R{MOCK_WORK_ORDERS.reduce((s, w) => s + w.estimatedCost, 0).toLocaleString()}</span>
          </span>
        </div>
      </div>

      {selectedWO && <WorkOrderDetailModal wo={selectedWO} onClose={() => setSelectedWO(null)} />}
      {createModal && <CreateWorkOrderModal onClose={() => setCreateModal(false)} />}
    </div>
  );
}