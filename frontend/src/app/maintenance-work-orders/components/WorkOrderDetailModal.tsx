'use client';
import React from 'react';
import { X, Calendar, DollarSign, User, MapPin, Clock } from 'lucide-react';
import type { WorkOrder } from '@/types';
import StatusBadge from '@/components/ui/StatusBadge';
import { toast } from 'sonner';
import Icon from '@/components/ui/AppIcon';

interface Props {
  wo: WorkOrder;
  onClose: () => void;
}

const TIMELINE_STEPS: { status: string; label: string }[] = [
  { status: 'new', label: 'Work Order Created' },
  { status: 'assigned', label: 'Contractor Assigned' },
  { status: 'in_progress', label: 'Work In Progress' },
  { status: 'pending_approval', label: 'Pending Approval' },
  { status: 'closed', label: 'Closed / Completed' },
];

const STATUS_ORDER = ['new', 'assigned', 'in_progress', 'pending_approval', 'closed'];

export default function WorkOrderDetailModal({ wo, onClose }: Props) {
  const currentStep = STATUS_ORDER.indexOf(wo.status);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-foreground/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-card rounded-2xl shadow-modal border border-border w-full max-w-2xl max-h-[90vh] overflow-y-auto scrollbar-thin scale-in">
        {/* Header */}
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 flex items-start justify-between z-10">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="font-bold text-lg text-foreground font-tabular">{wo.woNumber}</span>
              <StatusBadge type="priority" value={wo.priority} />
              <StatusBadge type="workorder" value={wo.status} />
            </div>
            <p className="text-sm text-muted-foreground">
              {wo.category} · Unit {wo.unitNumber}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-muted transition-colors flex-shrink-0"
          >
            <X size={18} className="text-muted-foreground" />
          </button>
        </div>

        <div className="p-6 space-y-6">
          {/* Description */}
          <div className="bg-muted rounded-xl p-4">
            <p className="text-sm font-semibold text-foreground mb-1">Description</p>
            <p className="text-sm text-muted-foreground leading-relaxed">{wo.description}</p>
            {wo.notes && (
              <p className="text-xs text-muted-foreground mt-2 italic border-t border-border pt-2">
                {wo.notes}
              </p>
            )}
          </div>

          {/* Key details grid */}
          <div className="grid grid-cols-2 gap-4">
            {[
              { icon: User, label: 'Reported By', value: wo.reportedBy },
              { icon: User, label: 'Assigned To', value: wo.assignedTo ?? 'Unassigned' },
              { icon: MapPin, label: 'Contractor', value: wo.contractorCompany ?? '—' },
              { icon: Calendar, label: 'Created', value: wo.createdDate },
              { icon: Clock, label: 'Target Date', value: wo.targetDate },
              { icon: Calendar, label: 'Closed Date', value: wo.closedDate ?? '—' },
              {
                icon: DollarSign,
                label: 'Est. Cost',
                value: `R${wo.estimatedCost.toLocaleString()}`,
              },
              {
                icon: DollarSign,
                label: 'Actual Cost',
                value: wo.actualCost ? `R${wo.actualCost.toLocaleString()}` : 'Pending',
              },
            ].map((d, i) => {
              const Icon = d.icon;
              return (
                <div key={`wod-${i}`} className="flex items-start gap-2.5">
                  <Icon size={14} className="text-muted-foreground mt-0.5 flex-shrink-0" />
                  <div>
                    <p className="text-xs text-muted-foreground">{d.label}</p>
                    <p className="text-sm font-semibold text-foreground">{d.value}</p>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Status timeline */}
          <div>
            <p className="text-sm font-semibold text-foreground mb-3">Progress Timeline</p>
            <div className="relative">
              <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-border" />
              <div className="space-y-3">
                {TIMELINE_STEPS.map((step, i) => {
                  const isDone = i <= currentStep;
                  const isCurrent = i === currentStep;
                  return (
                    <div
                      key={`tl-${step.status}`}
                      className="flex items-center gap-3 relative pl-10"
                    >
                      <div
                        className={[
                          'absolute left-2.5 w-3 h-3 rounded-full border-2 -translate-x-1/2',
                          isDone ? 'bg-primary border-primary' : 'bg-card border-border',
                          isCurrent ? 'ring-2 ring-primary/30' : '',
                        ].join(' ')}
                      />
                      <span
                        className={`text-sm ${isDone ? 'font-semibold text-foreground' : 'text-muted-foreground'}`}
                      >
                        {step.label}
                      </span>
                      {isCurrent && (
                        <span className="text-xs text-primary font-semibold bg-primary/10 px-2 py-0.5 rounded-full">
                          Current
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Actions */}
          {wo.status !== 'closed' && wo.status !== 'cancelled' && (
            <div className="flex gap-3 pt-2 border-t border-border">
              {wo.status === 'pending_approval' && (
                <button
                  onClick={() => {
                    toast.success(`WO ${wo.woNumber} approved and marked closed`);
                    onClose();
                  }}
                  className="btn-primary flex-1"
                >
                  Approve &amp; Close
                </button>
              )}
              {wo.status === 'new' && (
                <button
                  onClick={() => {
                    toast.success(`Work order assigned`);
                    onClose();
                  }}
                  className="btn-primary flex-1"
                >
                  Assign Contractor
                </button>
              )}
              <button
                onClick={() => {
                  toast.error(`WO ${wo.woNumber} cancelled`);
                  onClose();
                }}
                className="btn-ghost border border-border"
              >
                Cancel WO
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
