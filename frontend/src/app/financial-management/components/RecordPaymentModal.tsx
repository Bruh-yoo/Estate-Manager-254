'use client';
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { X, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { MOCK_UNITS } from '@/constants/mockData';

const schema = z.object({
  unitId: z.string().min(1, 'Please select a unit'),
  amount: z.number().min(1, 'Amount must be greater than 0'),
  paymentDate: z.string().min(1, 'Payment date required'),
  reference: z.string().min(3, 'Reference number required'),
  method: z.enum(['eft', 'cash', 'card', 'debit_order']),
  notes: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

export default function RecordPaymentModal({ onClose }: { onClose: () => void }) {
  const [isLoading, setIsLoading] = useState(false);
  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { method: 'eft' },
  });

  // Backend integration point: POST /api/payments
  const onSubmit = async (data: FormData) => {
    setIsLoading(true);
    await new Promise((r) => setTimeout(r, 1000));
    toast.success(`Payment of R${data.amount.toLocaleString()} recorded successfully`);
    setIsLoading(false);
    onClose();
  };

  const occupiedUnits = MOCK_UNITS.filter((u) => u.status === 'occupied');

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-foreground/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-card rounded-2xl shadow-modal border border-border w-full max-w-lg scale-in">
        <div className="flex items-center justify-between px-6 py-4 border-b border-border">
          <h2 className="text-lg font-bold text-foreground">Record Payment</h2>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-muted transition-colors">
            <X size={18} className="text-muted-foreground" />
          </button>
        </div>
        <form onSubmit={handleSubmit(onSubmit)} className="p-6 space-y-4" noValidate>
          <div>
            <label htmlFor="pay-unit" className="block text-sm font-semibold text-foreground mb-1.5">
              Unit <span className="text-danger">*</span>
            </label>
            <select id="pay-unit" className="input-field" {...register('unitId')}>
              <option value="">Select unit…</option>
              {occupiedUnits.map((u) => (
                <option key={`pay-unit-${u.id}`} value={u.id}>
                  {u.unitNumber} — {u.tenantName} (R{u.monthlyLevy.toLocaleString()} levy)
                </option>
              ))}
            </select>
            {errors.unitId && <p className="mt-1 text-xs text-danger">{errors.unitId.message}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="pay-amount" className="block text-sm font-semibold text-foreground mb-1.5">
                Amount (ZAR) <span className="text-danger">*</span>
              </label>
              <input id="pay-amount" type="number" className="input-field font-tabular" placeholder="0.00" {...register('amount', { valueAsNumber: true })} />
              {errors.amount && <p className="mt-1 text-xs text-danger">{errors.amount.message}</p>}
            </div>
            <div>
              <label htmlFor="pay-date" className="block text-sm font-semibold text-foreground mb-1.5">
                Payment Date <span className="text-danger">*</span>
              </label>
              <input id="pay-date" type="date" className="input-field" {...register('paymentDate')} />
              {errors.paymentDate && <p className="mt-1 text-xs text-danger">{errors.paymentDate.message}</p>}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="pay-ref" className="block text-sm font-semibold text-foreground mb-1.5">
                Reference <span className="text-danger">*</span>
              </label>
              <input id="pay-ref" type="text" placeholder="e.g. EFT-20260719-001" className="input-field font-tabular" {...register('reference')} />
              {errors.reference && <p className="mt-1 text-xs text-danger">{errors.reference.message}</p>}
            </div>
            <div>
              <label htmlFor="pay-method" className="block text-sm font-semibold text-foreground mb-1.5">Payment Method</label>
              <select id="pay-method" className="input-field" {...register('method')}>
                <option value="eft">EFT / Bank Transfer</option>
                <option value="debit_order">Debit Order</option>
                <option value="card">Card Payment</option>
                <option value="cash">Cash</option>
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="pay-notes" className="block text-sm font-semibold text-foreground mb-1.5">Notes</label>
            <textarea id="pay-notes" rows={2} placeholder="Optional notes…" className="input-field resize-none" {...register('notes')} />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="btn-ghost">Cancel</button>
            <button type="submit" disabled={isLoading} className="btn-primary">
              {isLoading ? <><Loader2 size={16} className="animate-spin" /> Recording…</> : 'Record Payment'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}