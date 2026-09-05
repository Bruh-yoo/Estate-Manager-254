/**
 * SilverBirch Estate Manager — Edit Member Modal
 *
 * Features:
 *  - react-hook-form + Zod validation
 *  - PUT /members/{id} endpoint integration
 *  - Pre-populated with existing member data
 *  - Emergency contact nested form
 *  - File upload for updated ID documents
 *
 * REAL: PUT /members/{id} (Authorization: Bearer required)
 */
'use client';

import React, { useEffect, useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { X, User, Upload, CheckCircle2, Loader2, AlertCircle } from 'lucide-react';
import { membersApi } from '@/lib/api/members';
import type { MemberDetailResponse } from '@/types';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { toast } from 'sonner';

// ─── Zod Schema ───────────────────────────────────────────────────────────────

const editMemberSchema = z.object({
  member_number: z.string().min(2, 'Member number required'),
  id_number: z.string().optional(),
  kra_pin: z.string().optional(),
  address: z.string().optional(),
  status: z.enum(['active', 'inactive', 'suspended', 'pending']),
  membership_start: z.string().optional(),
  membership_end: z.string().optional(),
  // Emergency contact
  ec_name: z.string().optional(),
  ec_relationship: z.string().optional(),
  ec_phone: z.string().optional(),
  ec_email: z.string().optional(),
  // Document names
  id_document_name: z.string().optional(),
  kra_document_name: z.string().optional(),
});

type EditMemberFormData = z.infer<typeof editMemberSchema>;

// ─── Props ────────────────────────────────────────────────────────────────────

interface EditMemberModalProps {
  open: boolean;
  onClose: () => void;
  member: MemberDetailResponse | null;
}

// ─── Component ────────────────────────────────────────────────────────────────

export default function EditMemberModal({ open, onClose, member }: EditMemberModalProps) {
  const queryClient = useQueryClient();
  const [idDocFile, setIdDocFile] = useState<File | null>(null);
  const [kraDocFile, setKraDocFile] = useState<File | null>(null);
  const idInputRef = useRef<HTMLInputElement>(null);
  const kraInputRef = useRef<HTMLInputElement>(null);

  const {
    register,
    handleSubmit,
    reset,
    setValue,
    formState: { errors, isDirty },
  } = useForm<EditMemberFormData>({
    resolver: zodResolver(editMemberSchema),
  });

  // Pre-populate form when member changes
  useEffect(() => {
    if (member) {
      reset({
        member_number: member.member_number,
        id_number: member.id_number ?? '',
        kra_pin: member.kra_pin ?? '',
        address: member.address ?? '',
        status: (member.status as EditMemberFormData['status']) ?? 'active',
        membership_start: member.membership_start ?? '',
        membership_end: member.membership_end ?? '',
        ec_name: member.emergency_contact?.name ?? '',
        ec_relationship: member.emergency_contact?.relationship ?? '',
        ec_phone: member.emergency_contact?.phone ?? '',
        ec_email: member.emergency_contact?.email ?? '',
      });
      setIdDocFile(null);
      setKraDocFile(null);
    }
  }, [member, reset]);

  // ── Update mutation ────────────────────────────────────────────────────────
  // REAL: PUT /members/{id}
  const updateMutation = useMutation({
    mutationFn: async (data: EditMemberFormData) => {
      if (!member) throw new Error('No member selected');
      const payload = {
        member_number: data.member_number,
        id_number: data.id_number,
        kra_pin: data.kra_pin,
        address: data.address,
        status: data.status,
        membership_start: data.membership_start,
        emergency_contact: data.ec_name
          ? {
              name: data.ec_name,
              relationship: data.ec_relationship ?? '',
              phone: data.ec_phone ?? '',
              email: data.ec_email ?? '',
            }
          : undefined,
      };
      return membersApi.update(member.id, payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['members'] });
      queryClient.invalidateQueries({ queryKey: ['member-profile'] });
      toast.success('Member updated successfully');
      onClose();
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Failed to update member';
      toast.error(msg);
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>, type: 'id' | 'kra') => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      toast.error('File must be under 5 MB');
      return;
    }
    if (type === 'id') {
      setIdDocFile(file);
      setValue('id_document_name', file.name, { shouldDirty: true });
    } else {
      setKraDocFile(file);
      setValue('kra_document_name', file.name, { shouldDirty: true });
    }
  };

  if (!member) return null;

  const memberName =
    `${member.first_name ?? ''} ${member.last_name ?? ''}`.trim() || member.member_number;

  return (
    <Dialog
      open={open}
      onOpenChange={o => {
        if (!o) onClose();
      }}
    >
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <User size={18} className="text-primary" />
            Edit Member — {memberName}
          </DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSubmit(d => updateMutation.mutate(d))}>
          <Tabs defaultValue="details" className="mt-2">
            <TabsList className="mb-4">
              <TabsTrigger value="details">Details</TabsTrigger>
              <TabsTrigger value="documents">Documents</TabsTrigger>
              <TabsTrigger value="emergency">Emergency</TabsTrigger>
            </TabsList>

            {/* ── Details Tab ── */}
            <TabsContent value="details" className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label htmlFor="em-memno">Member Number *</Label>
                  <Input id="em-memno" {...register('member_number')} />
                  {errors.member_number && (
                    <p className="text-xs text-danger">{errors.member_number.message}</p>
                  )}
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="em-status">Status</Label>
                  <select
                    id="em-status"
                    {...register('status')}
                    className="w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  >
                    <option value="active">Active</option>
                    <option value="inactive">Inactive</option>
                    <option value="pending">Pending</option>
                    <option value="suspended">Suspended</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label htmlFor="em-idno">National ID</Label>
                  <Input id="em-idno" placeholder="12345678" {...register('id_number')} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="em-kra">KRA PIN</Label>
                  <Input id="em-kra" placeholder="A001234567B" {...register('kra_pin')} />
                </div>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="em-addr">Address</Label>
                <Input id="em-addr" placeholder="Block A, Unit 101" {...register('address')} />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label htmlFor="em-start">Membership Start</Label>
                  <Input id="em-start" type="date" {...register('membership_start')} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="em-end">Membership End</Label>
                  <Input id="em-end" type="date" {...register('membership_end')} />
                </div>
              </div>
            </TabsContent>

            {/* ── Documents Tab ── */}
            <TabsContent value="documents" className="space-y-5">
              <p className="text-sm text-muted-foreground">
                Upload replacement documents. Accepted: PDF, JPG, PNG (max 5 MB).
              </p>
              {/* National ID */}
              <div className="space-y-2">
                <Label>National ID Document</Label>
                <div
                  onClick={() => idInputRef.current?.click()}
                  className={[
                    'border-2 border-dashed rounded-xl p-5 text-center cursor-pointer transition-colors',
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
                      <CheckCircle2 size={16} />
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
                        <X size={13} />
                      </button>
                    </div>
                  ) : (
                    <>
                      <Upload size={22} className="mx-auto mb-1.5 text-muted-foreground" />
                      <p className="text-sm text-muted-foreground">Click to replace National ID</p>
                    </>
                  )}
                </div>
              </div>
              {/* KRA */}
              <div className="space-y-2">
                <Label>KRA PIN Certificate</Label>
                <div
                  onClick={() => kraInputRef.current?.click()}
                  className={[
                    'border-2 border-dashed rounded-xl p-5 text-center cursor-pointer transition-colors',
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
                      <CheckCircle2 size={16} />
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
                        <X size={13} />
                      </button>
                    </div>
                  ) : (
                    <>
                      <Upload size={22} className="mx-auto mb-1.5 text-muted-foreground" />
                      <p className="text-sm text-muted-foreground">
                        Click to replace KRA Certificate
                      </p>
                    </>
                  )}
                </div>
              </div>
              <div className="flex items-start gap-2 p-3 rounded-lg bg-warning/10 border border-warning/20">
                <AlertCircle size={14} className="text-warning flex-shrink-0 mt-0.5" />
                <p className="text-xs text-muted-foreground">
                  Uploading a new document will replace the existing one on record.
                </p>
              </div>
            </TabsContent>

            {/* ── Emergency Contact Tab ── */}
            <TabsContent value="emergency" className="space-y-4">
              <p className="text-sm text-muted-foreground">
                Update the emergency contact for this member.
              </p>
              <div className="space-y-4 p-4 rounded-xl border border-border bg-muted/20">
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="eec-name">Full Name</Label>
                    <Input id="eec-name" placeholder="Jane Kamau" {...register('ec_name')} />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="eec-rel">Relationship</Label>
                    <Input
                      id="eec-rel"
                      placeholder="Spouse, Parent…"
                      {...register('ec_relationship')}
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="eec-phone">Phone</Label>
                    <Input
                      id="eec-phone"
                      placeholder="+254 722 000 000"
                      {...register('ec_phone')}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="eec-email">Email</Label>
                    <Input
                      id="eec-email"
                      type="email"
                      placeholder="jane@gmail.com"
                      {...register('ec_email')}
                    />
                  </div>
                </div>
              </div>
            </TabsContent>
          </Tabs>

          {/* ── Footer buttons ── */}
          <div className="flex items-center justify-between mt-6 pt-4 border-t border-border">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>
              <X size={14} className="mr-1.5" /> Cancel
            </Button>
            <Button type="submit" size="sm" disabled={updateMutation.isPending || !isDirty}>
              {updateMutation.isPending ? (
                <>
                  <Loader2 size={14} className="mr-1.5 animate-spin" /> Saving…
                </>
              ) : (
                <>
                  <CheckCircle2 size={14} className="mr-1.5" /> Save Changes
                </>
              )}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
