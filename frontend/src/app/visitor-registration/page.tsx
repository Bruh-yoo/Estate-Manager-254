/**
 * Estate Manager — Visitor Registration Screen (Member Portal)
 *
 * Form fields: visitor name, ID number, vehicle registration, purpose,
 * expected date/time, contact resident.
 *
 * Submits to POST /api/v1/visitor/register.
 * Shows confirmation toast + visitor reference code on success.
 */
'use client';

import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Users,
  Car,
  Calendar,
  FileText,
  Phone,
  CheckCircle2,
  Copy,
  Check,
  ArrowLeft,
  Loader2,
  ClipboardList,
} from 'lucide-react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

import Link from 'next/link';
import { visitorApi, formatVisitorReference } from '@/lib/api/visitor';

// ─── Validation Schema ────────────────────────────────────────────────────────

const visitorSchema = z.object({
  visitor_name: z.string().min(2, 'Visitor name is required (min 2 characters)'),
  id_number: z.string().min(5, 'ID/Passport number is required'),
  vehicle_registration: z.string().optional(),
  purpose: z.enum(
    ['visit', 'delivery', 'contractor', 'maintenance', 'other'],
    'Please select a purpose'
  ),
  expected_date: z.string().min(1, 'Expected date is required'),
  expected_time: z.string().min(1, 'Expected time is required'),
  contact_resident: z.string().min(2, 'Resident name or unit number is required'),
  notes: z.string().optional(),
});

type VisitorFormData = z.infer<typeof visitorSchema>;

// ─── Purpose options ──────────────────────────────────────────────────────────

const PURPOSE_OPTIONS = [
  { value: 'visit', label: 'Personal Visit', icon: '👤' },
  { value: 'delivery', label: 'Delivery', icon: '📦' },
  { value: 'contractor', label: 'Contractor / Service', icon: '🔧' },
  { value: 'maintenance', label: 'Maintenance', icon: '🛠️' },
  { value: 'other', label: 'Other', icon: '📋' },
];

// ─── Confirmation Card ────────────────────────────────────────────────────────

interface ConfirmationCardProps {
  referenceCode: string;
  visitorName: string;
  expectedDate: string;
  expectedTime: string;
  onRegisterAnother: () => void;
}

function ConfirmationCard({
  referenceCode,
  visitorName,
  expectedDate,
  expectedTime,
  onRegisterAnother,
}: ConfirmationCardProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(referenceCode);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.4, ease: 'easeOut' }}
    >
      <Card className="border-2" style={{ borderColor: 'var(--accent)' }}>
        <CardContent className="p-8 text-center">
          {/* Success icon */}
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.1, type: 'spring', stiffness: 200 }}
            className="w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6"
            style={{ backgroundColor: 'rgba(74, 222, 0, 0.15)' }}
          >
            <CheckCircle2 size={40} style={{ color: 'var(--accent)' }} />
          </motion.div>

          <h2 className="text-2xl font-bold text-foreground mb-2">Visitor Registered!</h2>
          <p className="text-muted-foreground text-sm mb-6">
            <strong>{visitorName}</strong> has been registered for <strong>{expectedDate}</strong>{' '}
            at <strong>{expectedTime}</strong>. Share the reference code with your visitor for gate
            access.
          </p>

          {/* Reference code display */}
          <div className="bg-muted rounded-2xl p-6 mb-6">
            <p className="text-xs font-semibold text-muted-foreground uppercase tracking-widest mb-2">
              Visitor Reference Code
            </p>
            <div className="flex items-center justify-center gap-3">
              <span className="text-3xl font-bold font-mono tracking-widest text-foreground">
                {referenceCode}
              </span>
              <button
                onClick={handleCopy}
                className="p-2 rounded-lg transition-all duration-150 hover:scale-110"
                style={{ backgroundColor: 'rgba(74, 222, 0, 0.15)' }}
                aria-label="Copy reference code"
              >
                {copied ? (
                  <Check size={18} style={{ color: 'var(--accent)' }} />
                ) : (
                  <Copy size={18} style={{ color: 'var(--accent)' }} />
                )}
              </button>
            </div>
            <p className="text-xs text-muted-foreground mt-3">
              Present this code at the gate or share with your visitor
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <Button variant="outline" onClick={onRegisterAnother} className="gap-2">
              <ClipboardList size={16} />
              Register Another Visitor
            </Button>
            <Button asChild>
              <Link href="/member-portal" className="gap-2">
                <ArrowLeft size={16} />
                Back to Portal
              </Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function VisitorRegistrationPage() {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [referenceCode, setReferenceCode] = useState('');
  const [submittedData, setSubmittedData] = useState<VisitorFormData | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<VisitorFormData>({
    resolver: zodResolver(visitorSchema),
    defaultValues: {
      purpose: 'visit',
    },
  });

  const onSubmit = async (data: VisitorFormData) => {
    setIsSubmitting(true);
    try {
      const expectedCheckIn = new Date(`${data.expected_date}T${data.expected_time}:00`);
      const purposeParts = [
        `Purpose: ${data.purpose}`,
        `Resident/Unit: ${data.contact_resident}`,
        data.vehicle_registration ? `Vehicle: ${data.vehicle_registration.toUpperCase()}` : null,
        data.notes ? `Notes: ${data.notes}` : null,
      ].filter(Boolean);

      const registration = await visitorApi.register({
        visitor_name: data.visitor_name,
        visitor_id_type: 'national_id',
        visitor_id_number: data.id_number,
        purpose: purposeParts.join(' | '),
        expected_check_in: expectedCheckIn.toISOString(),
      });

      const code = formatVisitorReference(registration);

      setReferenceCode(code);
      setSubmittedData(data);
      setSubmitted(true);

      toast.success(`Visitor registered! Reference: ${code}`, {
        duration: 6000,
        description: `${data.visitor_name} is expected on ${data.expected_date} at ${data.expected_time}`,
      });
    } catch {
      toast.error('Failed to register visitor. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRegisterAnother = () => {
    setSubmitted(false);
    setReferenceCode('');
    setSubmittedData(null);
    reset();
  };

  // Get today's date as min for date picker
  const today = new Date().toISOString().split('T')[0];

  return (
    <AppLayout activeRoute="/visitor-registration">
      <PageTransition>
        <div className="max-w-2xl mx-auto space-y-6">
          {/* Page header */}
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="sm" asChild className="gap-2">
              <Link href="/member-portal">
                <ArrowLeft size={16} />
                Member Portal
              </Link>
            </Button>
          </div>

          <div>
            <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
              <Users size={24} style={{ color: 'var(--accent)' }} />
              Register a Visitor
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              Pre-register your visitor for seamless gate access
            </p>
          </div>

          <AnimatePresence mode="wait">
            {submitted && submittedData ? (
              <ConfirmationCard
                key="confirmation"
                referenceCode={referenceCode}
                visitorName={submittedData.visitor_name}
                expectedDate={submittedData.expected_date}
                expectedTime={submittedData.expected_time}
                onRegisterAnother={handleRegisterAnother}
              />
            ) : (
              <motion.div
                key="form"
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -16 }}
                transition={{ duration: 0.3 }}
              >
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base flex items-center gap-2">
                      <ClipboardList size={18} style={{ color: 'var(--accent)' }} />
                      Visitor Details
                    </CardTitle>
                    <CardDescription>
                      Fill in the visitor information below. All fields marked * are required.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
                      {/* Visitor Name */}
                      <div className="space-y-1.5">
                        <Label htmlFor="visitor_name">
                          Visitor Name <span className="text-danger">*</span>
                        </Label>
                        <div className="relative">
                          <Users
                            size={15}
                            className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
                          />
                          <Input
                            id="visitor_name"
                            placeholder="Full name of visitor"
                            className="pl-9"
                            aria-invalid={!!errors.visitor_name}
                            {...register('visitor_name')}
                          />
                        </div>
                        {errors.visitor_name && (
                          <p className="text-xs text-danger" role="alert">
                            {errors.visitor_name.message}
                          </p>
                        )}
                      </div>

                      {/* ID Number */}
                      <div className="space-y-1.5">
                        <Label htmlFor="id_number">
                          ID / Passport Number <span className="text-danger">*</span>
                        </Label>
                        <div className="relative">
                          <FileText
                            size={15}
                            className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
                          />
                          <Input
                            id="id_number"
                            placeholder="National ID or Passport number"
                            className="pl-9"
                            aria-invalid={!!errors.id_number}
                            {...register('id_number')}
                          />
                        </div>
                        {errors.id_number && (
                          <p className="text-xs text-danger" role="alert">
                            {errors.id_number.message}
                          </p>
                        )}
                      </div>

                      {/* Vehicle Registration */}
                      <div className="space-y-1.5">
                        <Label htmlFor="vehicle_registration">
                          Vehicle Registration{' '}
                          <span className="text-muted-foreground text-xs">(optional)</span>
                        </Label>
                        <div className="relative">
                          <Car
                            size={15}
                            className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
                          />
                          <Input
                            id="vehicle_registration"
                            placeholder="e.g. KCA 123A"
                            className="pl-9 uppercase"
                            {...register('vehicle_registration')}
                          />
                        </div>
                      </div>

                      {/* Purpose */}
                      <div className="space-y-1.5">
                        <Label>
                          Purpose of Visit <span className="text-danger">*</span>
                        </Label>
                        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                          {PURPOSE_OPTIONS.map(opt => (
                            <label
                              key={opt.value}
                              className="flex items-center gap-2 p-3 rounded-lg border border-border cursor-pointer transition-all duration-150 hover:border-accent has-[:checked]:border-accent has-[:checked]:bg-accent/10"
                            >
                              <input
                                type="radio"
                                value={opt.value}
                                className="sr-only"
                                {...register('purpose')}
                              />
                              <span className="text-base">{opt.icon}</span>
                              <span className="text-xs font-medium text-foreground">
                                {opt.label}
                              </span>
                            </label>
                          ))}
                        </div>
                        {errors.purpose && (
                          <p className="text-xs text-danger" role="alert">
                            {errors.purpose.message}
                          </p>
                        )}
                      </div>

                      {/* Expected Date & Time */}
                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-1.5">
                          <Label htmlFor="expected_date">
                            Expected Date <span className="text-danger">*</span>
                          </Label>
                          <div className="relative">
                            <Calendar
                              size={15}
                              className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
                            />
                            <Input
                              id="expected_date"
                              type="date"
                              min={today}
                              className="pl-9"
                              aria-invalid={!!errors.expected_date}
                              {...register('expected_date')}
                            />
                          </div>
                          {errors.expected_date && (
                            <p className="text-xs text-danger" role="alert">
                              {errors.expected_date.message}
                            </p>
                          )}
                        </div>
                        <div className="space-y-1.5">
                          <Label htmlFor="expected_time">
                            Expected Time <span className="text-danger">*</span>
                          </Label>
                          <Input
                            id="expected_time"
                            type="time"
                            aria-invalid={!!errors.expected_time}
                            {...register('expected_time')}
                          />
                          {errors.expected_time && (
                            <p className="text-xs text-danger" role="alert">
                              {errors.expected_time.message}
                            </p>
                          )}
                        </div>
                      </div>

                      {/* Contact Resident */}
                      <div className="space-y-1.5">
                        <Label htmlFor="contact_resident">
                          Contact Resident / Unit <span className="text-danger">*</span>
                        </Label>
                        <div className="relative">
                          <Phone
                            size={15}
                            className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
                          />
                          <Input
                            id="contact_resident"
                            placeholder="Resident name or unit number (e.g. A101 — Jane Kamau)"
                            className="pl-9"
                            aria-invalid={!!errors.contact_resident}
                            {...register('contact_resident')}
                          />
                        </div>
                        {errors.contact_resident && (
                          <p className="text-xs text-danger" role="alert">
                            {errors.contact_resident.message}
                          </p>
                        )}
                      </div>

                      {/* Notes */}
                      <div className="space-y-1.5">
                        <Label htmlFor="notes">
                          Additional Notes{' '}
                          <span className="text-muted-foreground text-xs">(optional)</span>
                        </Label>
                        <textarea
                          id="notes"
                          rows={3}
                          placeholder="Any special instructions or additional information…"
                          className="input-field resize-none"
                          {...register('notes')}
                        />
                      </div>

                      {/* Info banner */}
                      <div
                        className="flex items-start gap-3 p-4 rounded-xl border"
                        style={{
                          backgroundColor: 'rgba(74, 222, 0, 0.08)',
                          borderColor: 'rgba(74, 222, 0, 0.3)',
                        }}
                      >
                        <CheckCircle2
                          size={16}
                          className="flex-shrink-0 mt-0.5"
                          style={{ color: 'var(--accent)' }}
                        />
                        <p className="text-xs text-foreground leading-relaxed">
                          A unique visitor reference code will be generated upon submission. Share
                          this code with your visitor for quick gate clearance.
                        </p>
                      </div>

                      {/* Submit */}
                      <div className="flex gap-3 pt-2">
                        <Button type="button" variant="outline" asChild className="flex-1">
                          <Link href="/member-portal">Cancel</Link>
                        </Button>
                        <Button type="submit" disabled={isSubmitting} className="flex-1 gap-2">
                          {isSubmitting ? (
                            <>
                              <Loader2 size={16} className="animate-spin" /> Registering…
                            </>
                          ) : (
                            <>
                              <Users size={16} /> Register Visitor
                            </>
                          )}
                        </Button>
                      </div>
                    </form>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
