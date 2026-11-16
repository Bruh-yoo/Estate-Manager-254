'use client';

import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Loader2, ShieldAlert } from 'lucide-react';
import { toast } from 'sonner';
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/lib/api/auth';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

const schema = z
  .object({
    current_password: z.string().min(8, 'Current password is required'),
    new_password: z.string().min(8, 'New password must be at least 8 characters'),
    confirm_password: z.string().min(8, 'Confirm your new password'),
  })
  .refine(d => d.new_password === d.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  })
  .refine(d => d.new_password !== d.current_password, {
    message: 'New password must be different',
    path: ['new_password'],
  });

type FormData = z.infer<typeof schema>;

export default function ForcePasswordResetModal() {
  const passwordChangePrompt = useAuthStore(s => s.passwordChangePrompt);
  const passwordChangePromptMax = useAuthStore(s => s.passwordChangePromptMax);
  const passwordChangeRequired = useAuthStore(s => s.passwordChangeRequired);
  const clearPasswordChangeFlags = useAuthStore(s => s.clearPasswordChangeFlags);
  const dismissPasswordChangePrompt = useAuthStore(s => s.dismissPasswordChangePrompt);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const promptLabel = `Prompt ${Math.min(passwordChangePrompt, passwordChangePromptMax)} of ${passwordChangePromptMax}`;
  const canDismiss = !passwordChangeRequired;

  const onSubmit = async (data: FormData) => {
    setSubmitting(true);
    try {
      await authApi.changePassword(data.current_password, data.new_password);
      clearPasswordChangeFlags();
      reset();
      toast.success('Password updated. You can continue using the portal.');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Could not update password';
      toast.error(message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-foreground/40 backdrop-blur-sm p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="force-password-title"
        className="w-full max-w-md rounded-lg border border-border bg-background p-6 shadow-none"
      >
        <div className="flex items-start gap-3 mb-4">
          <ShieldAlert className="h-5 w-5 text-amber-700 mt-0.5 shrink-0" />
          <div>
            <h2 id="force-password-title" className="text-lg font-semibold text-foreground">
              Change temporary password
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              You signed in with a SilverBirch default password. Set a personal password to
              continue. {promptLabel}
              {passwordChangeRequired
                ? ' — this step is required before using the rest of the app.'
                : ' — you can skip for now, but you will be asked again (up to 3 times).'}
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="current_password">Current (temporary) password</Label>
            <Input
              id="current_password"
              type="password"
              autoComplete="current-password"
              {...register('current_password')}
            />
            {errors.current_password && (
              <p className="text-xs text-destructive">{errors.current_password.message}</p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="new_password">New password</Label>
            <Input
              id="new_password"
              type="password"
              autoComplete="new-password"
              {...register('new_password')}
            />
            {errors.new_password && (
              <p className="text-xs text-destructive">{errors.new_password.message}</p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="confirm_password">Confirm new password</Label>
            <Input
              id="confirm_password"
              type="password"
              autoComplete="new-password"
              {...register('confirm_password')}
            />
            {errors.confirm_password && (
              <p className="text-xs text-destructive">{errors.confirm_password.message}</p>
            )}
          </div>

          <div className="flex flex-col-reverse sm:flex-row gap-2 sm:justify-end pt-2">
            {canDismiss && (
              <Button
                type="button"
                variant="ghost"
                onClick={() => dismissPasswordChangePrompt()}
                disabled={submitting}
              >
                Remind me later
              </Button>
            )}
            <Button type="submit" disabled={submitting}>
              {submitting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Saving…
                </>
              ) : (
                'Update password'
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
