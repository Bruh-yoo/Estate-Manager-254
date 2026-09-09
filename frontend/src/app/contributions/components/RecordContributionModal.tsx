'use client';

import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { X, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { contributionsApi } from '@/lib/api/contributions';
import { membersApi } from '@/lib/api/members';
import { propertiesApi } from '@/lib/api/properties';
import type { MemberResponse, PlotResponse } from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

const schema = z.object({
  member_id: z.string().min(1, 'Select a member'),
  plot_id: z.string().min(1, 'Select a plot'),
  due_date: z.string().min(1, 'Due date is required'),
  amount_due: z.number().min(1, 'Amount must be greater than 0'),
  reference_number: z.string().optional(),
  status: z.enum(['pending', 'paid', 'overdue', 'partial']).optional(),
});

type FormData = z.infer<typeof schema>;

interface Props {
  onClose: () => void;
  onCreated?: () => void;
}

export default function RecordContributionModal({ onClose, onCreated }: Props) {
  const [members, setMembers] = useState<MemberResponse[]>([]);
  const [plots, setPlots] = useState<PlotResponse[]>([]);
  const [loadingOptions, setLoadingOptions] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      due_date: new Date().toISOString().slice(0, 10),
      status: 'pending',
    },
  });

  useEffect(() => {
    Promise.all([
      membersApi.list({ skip: 0, limit: 200 }),
      propertiesApi.list({ skip: 0, limit: 200 }),
    ])
      .then(([m, p]) => {
        setMembers(m);
        setPlots(p);
      })
      .catch(() => {
        toast.error('Could not load members or plots');
      })
      .finally(() => setLoadingOptions(false));
  }, []);

  const onSubmit = async (data: FormData) => {
    setIsSubmitting(true);
    try {
      await contributionsApi.create({
        member_id: data.member_id,
        plot_id: Number(data.plot_id),
        due_date: data.due_date,
        amount_due: data.amount_due,
        reference_number: data.reference_number,
        status: data.status,
      });
      toast.success('Contribution recorded successfully');
      onCreated?.();
      onClose();
    } catch {
      toast.error('Failed to record contribution');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-foreground/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-card rounded-2xl shadow-modal border border-border w-full max-w-lg max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 flex items-center justify-between">
          <h2 className="text-lg font-bold text-foreground">Record Contribution</h2>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-muted transition-colors">
            <X size={18} className="text-muted-foreground" />
          </button>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="p-6 space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="contrib-member">Member</Label>
            <select
              id="contrib-member"
              className="input-field"
              disabled={loadingOptions}
              {...register('member_id')}
            >
              <option value="">Select member…</option>
              {members.map(m => (
                <option key={m.id} value={m.id}>
                  {m.first_name} {m.last_name} ({m.member_number})
                </option>
              ))}
            </select>
            {errors.member_id && <p className="text-xs text-danger">{errors.member_id.message}</p>}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="contrib-plot">Plot</Label>
            <select
              id="contrib-plot"
              className="input-field"
              disabled={loadingOptions}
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
              <Label htmlFor="contrib-due">Due Date</Label>
              <Input id="contrib-due" type="date" {...register('due_date')} />
              {errors.due_date && <p className="text-xs text-danger">{errors.due_date.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="contrib-amount">Amount Due (KES)</Label>
              <Input
                id="contrib-amount"
                type="number"
                step="0.01"
                {...register('amount_due', { valueAsNumber: true })}
              />
              {errors.amount_due && (
                <p className="text-xs text-danger">{errors.amount_due.message}</p>
              )}
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="contrib-ref">Reference (optional)</Label>
            <Input
              id="contrib-ref"
              placeholder="CONT-2026-07-A101"
              {...register('reference_number')}
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting || loadingOptions}>
              {isSubmitting ? (
                <>
                  <Loader2 size={16} className="animate-spin mr-2" /> Saving…
                </>
              ) : (
                'Save Contribution'
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
