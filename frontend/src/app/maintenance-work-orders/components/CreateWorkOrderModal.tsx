'use client';
import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { X, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { propertiesApi } from '@/lib/api/properties';
import { maintenanceApi } from '@/lib/api/maintenance';
import type { PlotResponse } from '@/types';

const schema = z.object({
  unitId: z.string().min(1, 'Please select a unit'),
  category: z.string().min(1, 'Category required'),
  description: z.string().min(10, 'Please provide a detailed description (min 10 characters)'),
  priority: z.enum(['critical', 'high', 'medium', 'low']),
  targetDate: z.string().min(1, 'Target completion date required'),
  estimatedCost: z.number().min(0),
  assignedTo: z.string().optional(),
  contractorCompany: z.string().optional(),
  reportedBy: z.string().min(2, 'Reported by required'),
});

type FormData = z.infer<typeof schema>;

const CATEGORIES = [
  'Plumbing',
  'Electrical',
  'HVAC',
  'Landscaping',
  'Painting',
  'General Maintenance',
  'Security',
  'Roofing',
  'Pest Control',
];
const CONTRACTORS = [
  { name: 'Bongani Mthembu', company: 'AquaFix Plumbing' },
  { name: 'Siphamandla Dube', company: 'Volt Masters Electrical' },
  { name: 'Kabelo Moagi', company: 'CoolAir HVAC Services' },
  { name: 'Vusi Khumalo', company: 'GreenThumb Landscapes' },
  { name: 'Thandi Ntuli', company: 'SecureGate Solutions' },
];

export default function CreateWorkOrderModal({
  onClose,
  onCreated,
}: {
  onClose: () => void;
  onCreated?: () => void;
}) {
  const [isLoading, setIsLoading] = useState(false);
  const [plots, setPlots] = useState<PlotResponse[]>([]);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { priority: 'medium', estimatedCost: 0 },
  });

  useEffect(() => {
    propertiesApi
      .list({ limit: 200 })
      .then(setPlots)
      .catch(() => setPlots([]));
  }, []);

  const plotOptions = plots.map(p => ({
    id: String(p.id),
    label: `${p.plot_number}${p.block ? ` — ${p.block}` : ''}`,
  }));

  const onSubmit = async (data: FormData) => {
    setIsLoading(true);
    try {
      const priority = data.priority === 'critical' ? 'urgent' : data.priority;
      await maintenanceApi.createWorkOrder({
        plot_id: Number(data.unitId),
        title: `[${data.category}] ${data.description.slice(0, 80)}`,
        description: [
          data.description,
          data.reportedBy ? `Reported by: ${data.reportedBy}` : null,
          data.contractorCompany ? `Contractor: ${data.contractorCompany}` : null,
          data.targetDate ? `Target date: ${data.targetDate}` : null,
          data.estimatedCost ? `Estimated cost: KES ${data.estimatedCost}` : null,
        ]
          .filter(Boolean)
          .join('\n'),
        priority,
      });
      toast.success('Work order created successfully');
      onCreated?.();
      onClose();
    } catch {
      toast.error('Failed to create work order. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-foreground/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-card rounded-2xl shadow-modal border border-border w-full max-w-2xl max-h-[90vh] overflow-y-auto scrollbar-thin scale-in">
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 flex items-center justify-between z-10">
          <h2 className="text-lg font-bold text-foreground">Create Work Order</h2>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-muted transition-colors">
            <X size={18} className="text-muted-foreground" />
          </button>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="p-6 space-y-5" noValidate>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="wo-unit"
                className="block text-sm font-semibold text-foreground mb-1.5"
              >
                Unit <span className="text-danger">*</span>
              </label>
              <select id="wo-unit" className="input-field" {...register('unitId')}>
                <option value="">Select unit…</option>
                {plotOptions.map(u => (
                  <option key={`wo-u-${u.id}`} value={u.id}>
                    {u.label}
                  </option>
                ))}
              </select>
              {errors.unitId && <p className="mt-1 text-xs text-danger">{errors.unitId.message}</p>}
            </div>
            <div>
              <label
                htmlFor="wo-cat"
                className="block text-sm font-semibold text-foreground mb-1.5"
              >
                Category <span className="text-danger">*</span>
              </label>
              <select id="wo-cat" className="input-field" {...register('category')}>
                <option value="">Select category…</option>
                {CATEGORIES.map(c => (
                  <option key={`cat-${c}`} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              {errors.category && (
                <p className="mt-1 text-xs text-danger">{errors.category.message}</p>
              )}
            </div>
          </div>

          <div>
            <label htmlFor="wo-desc" className="block text-sm font-semibold text-foreground mb-1.5">
              Description <span className="text-danger">*</span>
            </label>
            <p className="text-xs text-muted-foreground mb-1">
              Be specific — include symptoms, affected area, and any urgency factors
            </p>
            <textarea
              id="wo-desc"
              rows={3}
              className="input-field resize-none"
              placeholder="e.g. Burst geyser in bathroom ceiling — water dripping into unit below…"
              {...register('description')}
            />
            {errors.description && (
              <p className="mt-1 text-xs text-danger">{errors.description.message}</p>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label
                htmlFor="wo-priority"
                className="block text-sm font-semibold text-foreground mb-1.5"
              >
                Priority <span className="text-danger">*</span>
              </label>
              <select id="wo-priority" className="input-field" {...register('priority')}>
                <option value="critical">🔴 Critical</option>
                <option value="high">🟠 High</option>
                <option value="medium">🟡 Medium</option>
                <option value="low">🟢 Low</option>
              </select>
            </div>
            <div>
              <label
                htmlFor="wo-target"
                className="block text-sm font-semibold text-foreground mb-1.5"
              >
                Target Date <span className="text-danger">*</span>
              </label>
              <input
                id="wo-target"
                type="date"
                className="input-field"
                {...register('targetDate')}
              />
              {errors.targetDate && (
                <p className="mt-1 text-xs text-danger">{errors.targetDate.message}</p>
              )}
            </div>
            <div>
              <label
                htmlFor="wo-cost"
                className="block text-sm font-semibold text-foreground mb-1.5"
              >
                Est. Cost (KES)
              </label>
              <input
                id="wo-cost"
                type="number"
                className="input-field font-tabular"
                placeholder="0"
                {...register('estimatedCost', { valueAsNumber: true })}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="wo-contractor"
                className="block text-sm font-semibold text-foreground mb-1.5"
              >
                Assign Contractor
              </label>
              <select id="wo-contractor" className="input-field" {...register('contractorCompany')}>
                <option value="">Assign later…</option>
                {CONTRACTORS.map(c => (
                  <option key={`cont-${c.company}`} value={c.company}>
                    {c.name} — {c.company}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label
                htmlFor="wo-reported"
                className="block text-sm font-semibold text-foreground mb-1.5"
              >
                Reported By <span className="text-danger">*</span>
              </label>
              <input
                id="wo-reported"
                type="text"
                placeholder="e.g. Resident name or Estate Manager"
                className="input-field"
                {...register('reportedBy')}
              />
              {errors.reportedBy && (
                <p className="mt-1 text-xs text-danger">{errors.reportedBy.message}</p>
              )}
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-2 border-t border-border">
            <button type="button" onClick={onClose} className="btn-ghost">
              Cancel
            </button>
            <button type="submit" disabled={isLoading} className="btn-primary">
              {isLoading ? (
                <>
                  <Loader2 size={16} className="animate-spin" /> Creating…
                </>
              ) : (
                'Create Work Order'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
