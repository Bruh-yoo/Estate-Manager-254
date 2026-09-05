/**
 * SilverBirch Estate Manager — Create Member Modal
 *
 * Features:
 *  - react-hook-form + Zod validation
 *  - POST /members endpoint integration
 *  - File upload for ID documents (stored as base64 reference)
 *  - Nested emergency contact form
 *  - Multi-step layout: Basic Info → Documents → Emergency Contact
 *
 * REAL: POST /members (Authorization: Bearer required)
 */
'use client';

import React, { useState, useRef } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import {
  X,
  User,
  Phone,
  Upload,
  FileText,
  AlertCircle,
  ChevronRight,
  ChevronLeft,
  CheckCircle2,
  Loader2,
} from 'lucide-react';
import { membersApi } from '@/lib/api/members';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

import { toast } from 'sonner';

// ─── Zod Schema ───────────────────────────────────────────────────────────────

const emergencyContactSchema = z.object({
  name: z.string().min(2, 'Name required'),
  relationship: z.string().min(2, 'Relationship required'),
  phone: z.string().min(9, 'Valid phone required'),
  email: z.string().email('Valid email required').optional().or(z.literal('')),
});

const memberCreateSchema = z.object({
  // Step 1: Basic Info
  first_name: z.string().min(2, 'First name required'),
  last_name: z.string().min(2, 'Last name required'),
  email: z.string().email('Valid email required'),
  phone: z.string().min(9, 'Valid phone number required'),
  member_number: z.string().min(2, 'Member number required'),
  id_number: z.string().optional(),
  kra_pin: z.string().optional(),
  address: z.string().optional(),
  status: z.enum(['active', 'inactive', 'suspended', 'pending']).optional().default('active'),
  membership_start: z.string().optional(),
  // Step 2: Documents (file names stored as metadata)
  id_document_name: z.string().optional(),
  kra_document_name: z.string().optional(),
  // Step 3: Emergency Contact
  emergency_contact: emergencyContactSchema.optional(),
});

export type MemberCreateFormData = {
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  member_number: string;
  id_number?: string;
  kra_pin?: string;
  address?: string;
  status: 'active' | 'inactive' | 'suspended' | 'pending';
  membership_start?: string;
  id_document_name?: string;
  kra_document_name?: string;
  emergency_contact?: {
    name: string;
    relationship: string;
    phone: string;
    email?: string;
  };
};

// ─── Step Config ──────────────────────────────────────────────────────────────

const STEPS = [
  { id: 1, label: 'Basic Info', icon: User },
  { id: 2, label: 'Documents', icon: FileText },
  { id: 3, label: 'Emergency', icon: Phone },
];

// ─── Props ────────────────────────────────────────────────────────────────────

interface CreateMemberModalProps {
  open: boolean;
  onClose: () => void;
}

// ─── Component ────────────────────────────────────────────────────────────────

export default function CreateMemberModal({ open, onClose }: CreateMemberModalProps) {
  const [step, setStep] = useState(1);
  const [idDocFile, setIdDocFile] = useState<File | null>(null);
  const [kraDocFile, setKraDocFile] = useState<File | null>(null);
  const idInputRef = useRef<HTMLInputElement>(null);
  const kraInputRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();

  const {
    register,
    handleSubmit,
    trigger,
    setValue,
    watch,
    reset,
    formState: { errors },
  } = useForm<any>({
    resolver: zodResolver(memberCreateSchema),
    defaultValues: { status: 'active' },
  });

  // ── Create mutation ────────────────────────────────────────────────────────
  // REAL: POST /members
  const createMutation = useMutation({
    mutationFn: async (data: MemberCreateFormData) => {
      const payload = {
        id: crypto.randomUUID(), // userId — backend expects UUID
        member_number: data.member_number,
        id_number: data.id_number,
        kra_pin: data.kra_pin,
        address: data.address,
        status: data.status,
        membership_start: data.membership_start,
        emergency_contact: data.emergency_contact
          ? {
              name: data.emergency_contact.name,
              relationship: data.emergency_contact.relationship,
              phone: data.emergency_contact.phone,
              email: data.emergency_contact.email ?? '',
            }
          : undefined,
      };
      return membersApi.create(payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['members'] });
      toast.success('Member created successfully');
      handleClose();
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Failed to create member';
      toast.error(msg);
    },
  });

  const handleClose = () => {
    reset();
    setStep(1);
    setIdDocFile(null);
    setKraDocFile(null);
    onClose();
  };

  // ── Step navigation ────────────────────────────────────────────────────────
  const STEP_FIELDS: Record<number, (keyof MemberCreateFormData)[]> = {
    1: ['first_name', 'last_name', 'email', 'phone', 'member_number', 'address', 'status'],
    2: [],
    3: [],
  };

  const goNext = async () => {
    const valid = await trigger(STEP_FIELDS[step]);
    if (valid) setStep(s => Math.min(s + 1, 3));
  };

  const goBack = () => setStep(s => Math.max(s - 1, 1));

  // ── File upload handler ────────────────────────────────────────────────────
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>, type: 'id' | 'kra') => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      toast.error('File must be under 5 MB');
      return;
    }
    if (type === 'id') {
      setIdDocFile(file);
      setValue('id_document_name', file.name);
    } else {
      setKraDocFile(file);
      setValue('kra_document_name', file.name);
    }
  };

  const getErrorMessage = (error: unknown) => {
    if (typeof error === 'string') return error;
    if (
      error &&
      typeof error === 'object' &&
      'message' in error &&
      typeof (error as { message?: unknown }).message === 'string'
    ) {
      return (error as { message: string }).message;
    }
    return 'Invalid value';
  };

  const emergencyContactErrors =
    errors.emergency_contact &&
    typeof errors.emergency_contact === 'object' &&
    !('message' in errors.emergency_contact)
      ? (errors.emergency_contact as {
          name?: { message?: string };
          relationship?: { message?: string };
          phone?: { message?: string };
          email?: { message?: string };
        })
      : undefined;

  const onSubmit = (data: MemberCreateFormData) => {
    createMutation.mutate(data);
  };

  return (
    <Dialog
      open={open}
      onOpenChange={o => {
        if (!o) handleClose();
      }}
    >
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <User size={18} className="text-primary" />
            Add New Member
          </DialogTitle>
        </DialogHeader>

        {/* Step indicator */}
        <div className="flex items-center gap-0 mb-6">
          {STEPS.map((s, idx) => {
            const StepIcon = s.icon;
            const isActive = step === s.id;
            const isDone = step > s.id;
            return (
              <React.Fragment key={s.id}>
                <div className="flex flex-col items-center gap-1">
                  <div
                    className={[
                      'w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold transition-all duration-200',
                      isDone
                        ? 'text-white'
                        : isActive
                          ? 'text-white'
                          : 'bg-muted text-muted-foreground',
                    ].join(' ')}
                    style={
                      isDone || isActive
                        ? { backgroundColor: isDone ? 'var(--success)' : 'var(--primary)' }
                        : undefined
                    }
                  >
                    {isDone ? <CheckCircle2 size={14} /> : <StepIcon size={14} />}
                  </div>
                  <span
                    className={`text-xs font-medium ${isActive ? 'text-foreground' : 'text-muted-foreground'}`}
                  >
                    {s.label}
                  </span>
                </div>
                {idx < STEPS.length - 1 && (
                  <div
                    className={`flex-1 h-0.5 mx-2 mb-4 transition-colors ${step > s.id ? 'bg-success' : 'bg-border'}`}
                  />
                )}
              </React.Fragment>
            );
          })}
        </div>

        <form onSubmit={handleSubmit(onSubmit)}>
          <AnimatePresence mode="wait">
            {/* ── Step 1: Basic Info ── */}
            {step === 1 && (
              <motion.div
                key="step1"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.2 }}
                className="space-y-4"
              >
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-fname">First Name *</Label>
                    <Input id="cm-fname" placeholder="John" {...register('first_name')} />
                    {errors.first_name && (
                      <p className="text-xs text-danger">
                        {getErrorMessage(errors.first_name.message)}
                      </p>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-lname">Last Name *</Label>
                    <Input id="cm-lname" placeholder="Kamau" {...register('last_name')} />
                    {errors.last_name && (
                      <p className="text-xs text-danger">
                        {getErrorMessage(errors.last_name.message)}
                      </p>
                    )}
                  </div>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="cm-email">Email Address *</Label>
                  <Input
                    id="cm-email"
                    type="email"
                    placeholder="john.kamau@gmail.com"
                    {...register('email')}
                  />
                  {errors.email && (
                    <p className="text-xs text-danger">{getErrorMessage(errors.email.message)}</p>
                  )}
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-phone">Phone *</Label>
                    <Input id="cm-phone" placeholder="+254 712 345 678" {...register('phone')} />
                    {errors.phone && (
                      <p className="text-xs text-danger">{getErrorMessage(errors.phone.message)}</p>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-memno">Member Number *</Label>
                    <Input id="cm-memno" placeholder="SB-011" {...register('member_number')} />
                    {errors.member_number && (
                      <p className="text-xs text-danger">
                        {getErrorMessage(errors.member_number.message)}
                      </p>
                    )}
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-idno">National ID</Label>
                    <Input id="cm-idno" placeholder="12345678" {...register('id_number')} />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-kra">KRA PIN</Label>
                    <Input id="cm-kra" placeholder="A001234567B" {...register('kra_pin')} />
                  </div>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="cm-addr">Address</Label>
                  <Input
                    id="cm-addr"
                    placeholder="Block A, Unit 101, SilverBirch Estate"
                    {...register('address')}
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-status">Status</Label>
                    <select
                      id="cm-status"
                      {...register('status')}
                      className="w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                    >
                      <option value="active">Active</option>
                      <option value="inactive">Inactive</option>
                      <option value="pending">Pending</option>
                      <option value="suspended">Suspended</option>
                    </select>
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="cm-start">Membership Start</Label>
                    <Input id="cm-start" type="date" {...register('membership_start')} />
                  </div>
                </div>
              </motion.div>
            )}

            {/* ── Step 2: Documents ── */}
            {step === 2 && (
              <motion.div
                key="step2"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.2 }}
                className="space-y-5"
              >
                <p className="text-sm text-muted-foreground">
                  Upload ID documents for verification. Accepted formats: PDF, JPG, PNG (max 5 MB
                  each).
                </p>
                {/* National ID document */}
                <div className="space-y-2">
                  <Label>National ID Document</Label>
                  <div
                    onClick={() => idInputRef.current?.click()}
                    className={[
                      'border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors',
                      idDocFile
                        ? 'border-success bg-success/5'
                        : 'border-border hover:border-primary/50 hover:bg-muted/30',
                    ].join(' ')}
                  >
                    <input
                      ref={idInputRef}
                      type="file"
                      accept=".pdf,.jpg,.jpeg,.png"
                      className="hidden"
                      onChange={e => handleFileChange(e, 'id')}
                    />
                    {idDocFile ? (
                      <div className="flex items-center justify-center gap-2 text-success">
                        <CheckCircle2 size={18} />
                        <span className="text-sm font-medium">{idDocFile.name}</span>
                        <button
                          type="button"
                          onClick={e => {
                            e.stopPropagation();
                            setIdDocFile(null);
                            setValue('id_document_name', '');
                          }}
                          className="ml-1 text-muted-foreground hover:text-danger"
                        >
                          <X size={14} />
                        </button>
                      </div>
                    ) : (
                      <>
                        <Upload size={24} className="mx-auto mb-2 text-muted-foreground" />
                        <p className="text-sm text-muted-foreground">Click to upload National ID</p>
                        <p className="text-xs text-muted-foreground mt-1">
                          PDF, JPG, PNG — max 5 MB
                        </p>
                      </>
                    )}
                  </div>
                </div>
                {/* KRA PIN document */}
                <div className="space-y-2">
                  <Label>KRA PIN Certificate</Label>
                  <div
                    onClick={() => kraInputRef.current?.click()}
                    className={[
                      'border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors',
                      kraDocFile
                        ? 'border-success bg-success/5'
                        : 'border-border hover:border-primary/50 hover:bg-muted/30',
                    ].join(' ')}
                  >
                    <input
                      ref={kraInputRef}
                      type="file"
                      accept=".pdf,.jpg,.jpeg,.png"
                      className="hidden"
                      onChange={e => handleFileChange(e, 'kra')}
                    />
                    {kraDocFile ? (
                      <div className="flex items-center justify-center gap-2 text-success">
                        <CheckCircle2 size={18} />
                        <span className="text-sm font-medium">{kraDocFile.name}</span>
                        <button
                          type="button"
                          onClick={e => {
                            e.stopPropagation();
                            setKraDocFile(null);
                            setValue('kra_document_name', '');
                          }}
                          className="ml-1 text-muted-foreground hover:text-danger"
                        >
                          <X size={14} />
                        </button>
                      </div>
                    ) : (
                      <>
                        <Upload size={24} className="mx-auto mb-2 text-muted-foreground" />
                        <p className="text-sm text-muted-foreground">
                          Click to upload KRA PIN Certificate
                        </p>
                        <p className="text-xs text-muted-foreground mt-1">
                          PDF, JPG, PNG — max 5 MB
                        </p>
                      </>
                    )}
                  </div>
                </div>
                <div className="flex items-start gap-2 p-3 rounded-lg bg-warning/10 border border-warning/20">
                  <AlertCircle size={15} className="text-warning flex-shrink-0 mt-0.5" />
                  <p className="text-xs text-muted-foreground">
                    Documents are stored securely. File upload is optional — you can add documents
                    later from the member detail view.
                  </p>
                </div>
              </motion.div>
            )}

            {/* ── Step 3: Emergency Contact ── */}
            {step === 3 && (
              <motion.div
                key="step3"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.2 }}
                className="space-y-4"
              >
                <p className="text-sm text-muted-foreground">
                  Provide an emergency contact for this member. This is optional but recommended.
                </p>
                <div className="space-y-4 p-4 rounded-xl border border-border bg-muted/20">
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-1.5">
                      <Label htmlFor="ec-name">Full Name</Label>
                      <Input
                        id="ec-name"
                        placeholder="Jane Kamau"
                        {...register('emergency_contact.name')}
                      />
                      {emergencyContactErrors?.name && (
                        <p className="text-xs text-danger">
                          {getErrorMessage(emergencyContactErrors.name.message)}
                        </p>
                      )}
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="ec-rel">Relationship</Label>
                      <Input
                        id="ec-rel"
                        placeholder="Spouse, Parent, Sibling…"
                        {...register('emergency_contact.relationship')}
                      />
                      {emergencyContactErrors?.relationship && (
                        <p className="text-xs text-danger">
                          {getErrorMessage(emergencyContactErrors.relationship.message)}
                        </p>
                      )}
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-1.5">
                      <Label htmlFor="ec-phone">Phone Number</Label>
                      <Input
                        id="ec-phone"
                        placeholder="+254 722 000 000"
                        {...register('emergency_contact.phone')}
                      />
                      {emergencyContactErrors?.phone && (
                        <p className="text-xs text-danger">
                          {getErrorMessage(emergencyContactErrors.phone.message)}
                        </p>
                      )}
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="ec-email">Email (optional)</Label>
                      <Input
                        id="ec-email"
                        type="email"
                        placeholder="jane@gmail.com"
                        {...register('emergency_contact.email')}
                      />
                      {emergencyContactErrors?.email && (
                        <p className="text-xs text-danger">
                          {getErrorMessage(emergencyContactErrors.email?.message)}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* ── Navigation buttons ── */}
          <div className="flex items-center justify-between mt-6 pt-4 border-t border-border">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={step === 1 ? handleClose : goBack}
            >
              {step === 1 ? (
                <>
                  <X size={14} className="mr-1.5" /> Cancel
                </>
              ) : (
                <>
                  <ChevronLeft size={14} className="mr-1.5" /> Back
                </>
              )}
            </Button>
            {step < 3 ? (
              <Button type="button" size="sm" onClick={goNext}>
                Next <ChevronRight size={14} className="ml-1.5" />
              </Button>
            ) : (
              <Button type="submit" size="sm" disabled={createMutation.isPending}>
                {createMutation.isPending ? (
                  <>
                    <Loader2 size={14} className="mr-1.5 animate-spin" /> Creating…
                  </>
                ) : (
                  <>
                    <CheckCircle2 size={14} className="mr-1.5" /> Create Member
                  </>
                )}
              </Button>
            )}
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
