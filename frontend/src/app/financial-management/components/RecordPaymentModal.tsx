'use client';
import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { X, Loader2, Smartphone, Banknote } from 'lucide-react';
import { toast } from 'sonner';
import { membersApi } from '@/lib/api/members';
import { paymentsApi } from '@/lib/api/payments';
import { contributionsApi } from '@/lib/api/contributions';
import type { MemberResponse, ContributionResponse } from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

const mpesaSchema = z.object({
  member_id: z.string().min(1, 'Select a member'),
  contribution_id: z.string().optional(),
  phone_number: z.string().min(9, 'Enter a valid M-PESA number'),
  amount: z.number().min(1, 'Amount must be greater than 0'),
});

const manualSchema = z.object({
  member_id: z.string().min(1, 'Select a member'),
  amount: z.number().min(1, 'Amount must be greater than 0'),
  payment_date: z.string().min(1, 'Payment date required'),
  reference: z.string().min(3, 'Reference required'),
  payment_method: z.enum(['bank', 'cash', 'mpesa']),
});

type MpesaForm = z.infer<typeof mpesaSchema>;
type ManualForm = z.infer<typeof manualSchema>;

export default function RecordPaymentModal({ onClose }: { onClose: () => void }) {
  const [members, setMembers] = useState<MemberResponse[]>([]);
  const [contributions, setContributions] = useState<ContributionResponse[]>([]);
  const [loadingMembers, setLoadingMembers] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [polling, setPolling] = useState(false);

  const mpesaForm = useForm<MpesaForm>({
    resolver: zodResolver(mpesaSchema),
    defaultValues: { amount: 0 },
  });

  const manualForm = useForm<ManualForm>({
    resolver: zodResolver(manualSchema),
    defaultValues: {
      payment_date: new Date().toISOString().slice(0, 10),
      payment_method: 'bank',
    },
  });

  useEffect(() => {
    Promise.all([membersApi.list({ limit: 200 }), contributionsApi.list(0, 200)])
      .then(([m, c]) => {
        setMembers(m);
        setContributions(c);
      })
      .finally(() => setLoadingMembers(false));
  }, []);

  const pollMpesaStatus = async (checkoutId: string, maxAttempts = 12) => {
    setPolling(true);
    for (let i = 0; i < maxAttempts; i += 1) {
      await new Promise(r => setTimeout(r, 5000));
      try {
        const status = await paymentsApi.getMpesaStatus(checkoutId);
        if (status.status === 'completed') {
          toast.success(`M-PESA payment confirmed — ${status.mpesa_receipt_number ?? checkoutId}`);
          setPolling(false);
          onClose();
          return;
        }
        if (status.status === 'failed') {
          toast.error(status.result_description ?? 'M-PESA payment failed');
          setPolling(false);
          return;
        }
      } catch {
        // keep polling
      }
    }
    toast.message('Payment still pending — check status on your phone or refresh later');
    setPolling(false);
    onClose();
  };

  const onMpesaSubmit = async (data: MpesaForm) => {
    setIsSubmitting(true);
    try {
      const result = await paymentsApi.processMpesa({
        member_id: data.member_id,
        amount: data.amount,
        phone_number: data.phone_number,
        contribution_id: data.contribution_id ? Number(data.contribution_id) : undefined,
        account_reference: `LEVY-${data.member_id.slice(0, 8)}`,
        description: 'Estate levy payment',
      });

      if (result.simulated || result.status === 'completed') {
        toast.success(result.message);
        onClose();
        return;
      }

      toast.success('STK push sent — enter M-PESA PIN on your phone');
      await pollMpesaStatus(result.checkout_request_id);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'M-PESA STK push failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  const onManualSubmit = async (data: ManualForm) => {
    setIsSubmitting(true);
    try {
      await paymentsApi.create({
        member_id: data.member_id,
        amount: data.amount,
        payment_date: data.payment_date,
        payment_method: data.payment_method,
        reference: data.reference,
      });
      toast.success(`Payment of KES ${data.amount.toLocaleString()} recorded`);
      onClose();
    } catch {
      toast.error('Failed to record payment');
    } finally {
      setIsSubmitting(false);
    }
  };

  const memberContributions = (memberId: string) =>
    contributions.filter(c => c.member_id === memberId && c.status !== 'paid');

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-foreground/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-card rounded-2xl shadow-modal border border-border w-full max-w-lg scale-in max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between px-6 py-4 border-b border-border sticky top-0 bg-card z-10">
          <h2 className="text-lg font-bold text-foreground">Record Payment</h2>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-muted transition-colors">
            <X size={18} className="text-muted-foreground" />
          </button>
        </div>

        <div className="p-6">
          <Tabs defaultValue="mpesa">
            <TabsList className="grid w-full grid-cols-2 mb-4">
              <TabsTrigger value="mpesa" className="gap-1.5">
                <Smartphone size={14} /> M-PESA STK
              </TabsTrigger>
              <TabsTrigger value="manual" className="gap-1.5">
                <Banknote size={14} /> Manual
              </TabsTrigger>
            </TabsList>

            <TabsContent value="mpesa">
              <form onSubmit={mpesaForm.handleSubmit(onMpesaSubmit)} className="space-y-4">
                <div className="space-y-1.5">
                  <Label>Member</Label>
                  <select className="input-field w-full" {...mpesaForm.register('member_id')}>
                    <option value="">Select member…</option>
                    {members.map(m => (
                      <option key={m.id} value={m.id}>
                        {m.member_number} — {m.first_name} {m.last_name}
                      </option>
                    ))}
                  </select>
                  {mpesaForm.formState.errors.member_id && (
                    <p className="text-xs text-danger">
                      {mpesaForm.formState.errors.member_id.message}
                    </p>
                  )}
                </div>

                {mpesaForm.watch('member_id') && (
                  <div className="space-y-1.5">
                    <Label>Contribution (optional)</Label>
                    <select
                      className="input-field w-full"
                      {...mpesaForm.register('contribution_id')}
                    >
                      <option value="">General payment</option>
                      {memberContributions(mpesaForm.watch('member_id')).map(c => (
                        <option key={c.id} value={String(c.id)}>
                          {c.reference_number ?? `CONT-${c.id}`} — KES{' '}
                          {c.amount_due.toLocaleString()} ({c.status})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <Label>M-PESA Phone</Label>
                    <Input placeholder="07XX XXX XXX" {...mpesaForm.register('phone_number')} />
                    {mpesaForm.formState.errors.phone_number && (
                      <p className="text-xs text-danger">
                        {mpesaForm.formState.errors.phone_number.message}
                      </p>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    <Label>Amount (KES)</Label>
                    <Input
                      type="number"
                      step="1"
                      {...mpesaForm.register('amount', { valueAsNumber: true })}
                    />
                    {mpesaForm.formState.errors.amount && (
                      <p className="text-xs text-danger">
                        {mpesaForm.formState.errors.amount.message}
                      </p>
                    )}
                  </div>
                </div>

                <p className="text-xs text-muted-foreground bg-muted/50 rounded-lg p-3">
                  Sends a Safaricom STK push to the member&apos;s phone. Without Daraja credentials
                  configured, the backend runs in simulation mode.
                </p>

                <div className="flex justify-end gap-3 pt-2">
                  <Button type="button" variant="outline" onClick={onClose}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={isSubmitting || polling || loadingMembers}>
                    {isSubmitting || polling ? (
                      <>
                        <Loader2 size={16} className="animate-spin mr-1.5" />{' '}
                        {polling ? 'Waiting for PIN…' : 'Sending…'}
                      </>
                    ) : (
                      'Send STK Push'
                    )}
                  </Button>
                </div>
              </form>
            </TabsContent>

            <TabsContent value="manual">
              <form onSubmit={manualForm.handleSubmit(onManualSubmit)} className="space-y-4">
                <div className="space-y-1.5">
                  <Label>Member</Label>
                  <select className="input-field w-full" {...manualForm.register('member_id')}>
                    <option value="">Select member…</option>
                    {members.map(m => (
                      <option key={m.id} value={m.id}>
                        {m.member_number} — {m.first_name} {m.last_name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <Label>Amount (KES)</Label>
                    <Input
                      type="number"
                      {...manualForm.register('amount', { valueAsNumber: true })}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label>Payment Date</Label>
                    <Input type="date" {...manualForm.register('payment_date')} />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <Label>Reference</Label>
                    <Input
                      placeholder="Bank ref / receipt no."
                      {...manualForm.register('reference')}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label>Method</Label>
                    <select
                      className="input-field w-full"
                      {...manualForm.register('payment_method')}
                    >
                      <option value="bank">Bank Transfer</option>
                      <option value="cash">Cash</option>
                      <option value="mpesa">M-PESA (manual ref)</option>
                    </select>
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-2">
                  <Button type="button" variant="outline" onClick={onClose}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={isSubmitting || loadingMembers}>
                    {isSubmitting ? (
                      <>
                        <Loader2 size={16} className="animate-spin mr-1.5" /> Recording…
                      </>
                    ) : (
                      'Record Payment'
                    )}
                  </Button>
                </div>
              </form>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  );
}
