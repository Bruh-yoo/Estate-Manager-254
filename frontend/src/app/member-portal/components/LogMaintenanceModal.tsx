'use client';

import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { X, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { maintenanceApi } from '@/lib/api/maintenance';
import { propertiesApi } from '@/lib/api/properties';
import { useAuthStore } from '@/store/authStore';
import type { PlotResponse } from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

const schema = z.object({
  plot_id: z.string().min(1, 'Select your plot'),
  category: z.string().min(1, 'Category required'),
  title: z.string().min(5, 'Brief title required'),
  description: z.string().min(10, 'Please describe the issue (min 10 characters)'),
  priority: z.enum(['low', 'medium', 'high', 'urgent']),
});

type FormData = z.infer<typeof schema>;

const CATEGORIES = [
  'Plumbing',
  'Electrical',
  'HVAC',
  'Landscaping',
  'Security',
  'General Maintenance',
];

interface Props {
  onClose: () => void;
}

export default function LogMaintenanceModal({ onClose }: Props) {
  const { user } = useAuthStore();
  const [plots, setPlots] = useState<PlotResponse[]>([]);
  const [loadingPlots, setLoadingPlots] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { priority: 'medium', category: 'General Maintenance' },
  });

  useEffect(() => {
    propertiesApi
      .list({ limit: 200 })
      .then(setPlots)
      .catch(() => toast.error('Could not load plots'))
      .finally(() => setLoadingPlots(false));
  }, []);

  const onSubmit = async (data: FormData) => {
    setIsSubmitting(true);
    try {
      await maintenanceApi.createRequest({
        plot_id: Number(data.plot_id),
        member_id: user?.id,
        category: data.category.toLowerCase(),
        priority: data.priority,
        title: data.title,
        description: data.description,
      });
      toast.success('Maintenance request submitted');
      onClose();
    } catch {
      toast.error('Failed to submit maintenance request');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-foreground/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-card rounded-2xl shadow-modal border border-border w-full max-w-lg max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 flex items-center justify-between">
          <h2 className="text-lg font-bold text-foreground">Log Maintenance Request</h2>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-muted transition-colors">
            <X size={18} className="text-muted-foreground" />
          </button>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="p-6 space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="maint-plot">Plot</Label>
            <select
              id="maint-plot"
              className="input-field"
              disabled={loadingPlots}
              {...register('plot_id')}
            >
              <option value="">Select plot…</option>
              {plots.map(p => (
                <option key={p.id} value={p.id}>
                  {p.plot_number}
                  {p.block ? ` — ${p.block}` : ''}
                </option>
              ))}
            </select>
            {errors.plot_id && <p className="text-xs text-danger">{errors.plot_id.message}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label htmlFor="maint-cat">Category</Label>
              <select id="maint-cat" className="input-field" {...register('category')}>
                {CATEGORIES.map(c => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="maint-priority">Priority</Label>
              <select id="maint-priority" className="input-field" {...register('priority')}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="maint-title">Title</Label>
            <Input id="maint-title" placeholder="e.g. Leaking kitchen tap" {...register('title')} />
            {errors.title && <p className="text-xs text-danger">{errors.title.message}</p>}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="maint-desc">Description</Label>
            <textarea
              id="maint-desc"
              rows={4}
              className="input-field resize-none"
              {...register('description')}
            />
            {errors.description && (
              <p className="text-xs text-danger">{errors.description.message}</p>
            )}
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting || loadingPlots}>
              {isSubmitting ? (
                <>
                  <Loader2 size={16} className="animate-spin mr-2" /> Submitting…
                </>
              ) : (
                'Submit Request'
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
