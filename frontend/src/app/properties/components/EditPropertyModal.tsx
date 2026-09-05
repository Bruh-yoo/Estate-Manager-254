/**
 * Estate Manager — Edit Property Modal
 *
 * Pre-populated form for editing an existing property.
 * Submits to PUT /api/v1/properties/{id}.
 * Uses react-hook-form + Zod validation.
 */
'use client';

import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import { Loader2, Save, X, Building2, Plus } from 'lucide-react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { propertiesApi } from '@/lib/api/properties';
import type { PlotResponse, PlotDetailResponse } from '@/types';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';

// ─── Schema ───────────────────────────────────────────────────────────────────

const editPropertySchema = z.object({
  plot_number: z.string().min(1, 'Plot number is required'),
  block: z.string().optional(),
  size_sq_m: z.coerce.number().positive('Size must be a positive number').optional(),
  category: z.enum(['residential', 'commercial'], 'Please select a category'),
  type: z.enum(['detached', 'semi-detached', 'apartment', '']).optional(),
  lat: z.coerce.number().optional(),
  lng: z.coerce.number().optional(),
  status: z.enum(['available', 'occupied', 'reserved', 'maintenance'], 'Please select a status'),
});

type EditPropertyFormData = z.infer<typeof editPropertySchema>;

// ─── Props ────────────────────────────────────────────────────────────────────

interface EditPropertyModalProps {
  open: boolean;
  property: PlotResponse | PlotDetailResponse | null;
  onClose: () => void;
}

// ─── Component ────────────────────────────────────────────────────────────────

export default function EditPropertyModal({ open, property, onClose }: EditPropertyModalProps) {
  const queryClient = useQueryClient();
  const [amenities, setAmenities] = useState<string[]>([]);
  const [amenityInput, setAmenityInput] = useState('');

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<EditPropertyFormData>({
    resolver: zodResolver(editPropertySchema) as any,
  });

  const category = watch('category');

  // Pre-populate form when property changes
  useEffect(() => {
    if (property) {
      const detail = property as PlotDetailResponse;
      reset({
        plot_number: property.plot_number,
        block: property.block ?? '',
        size_sq_m: property.size_sq_m ?? undefined,
        category: property.category as 'residential' | 'commercial',
        type: (property.type as 'detached' | 'semi-detached' | 'apartment' | '') ?? '',
        status: property.status as 'available' | 'occupied' | 'reserved' | 'maintenance',
        lat: detail.coordinates?.lat ?? undefined,
        lng: detail.coordinates?.lng ?? undefined,
      } as EditPropertyFormData);
      setAmenities(detail.amenities ?? []);
    }
  }, [property, reset]);

  // PUT /properties/{id} mutation
  const mutation = useMutation({
    mutationFn: (payload: Partial<Record<string, unknown>>) =>
      propertiesApi.update(property!.id, payload as Parameters<typeof propertiesApi.update>[1]),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['properties'] });
      toast.success('Property updated successfully!');
      handleClose();
    },
    onError: () => {
      toast.error('Failed to update property. Please try again.');
    },
  });

  const handleClose = () => {
    reset();
    setAmenities([]);
    setAmenityInput('');
    onClose();
  };

  const addAmenity = () => {
    const trimmed = amenityInput.trim();
    if (trimmed && !amenities.includes(trimmed)) {
      setAmenities((prev: string[]) => [...prev, trimmed]);
    }
    setAmenityInput('');
  };

  const removeAmenity = (item: string) => {
    setAmenities((prev: string[]) => prev.filter((a: string) => a !== item));
  };

  const onSubmit = (data: EditPropertyFormData) => {
    const payload: Record<string, unknown> = {
      plot_number: data.plot_number,
      block: data.block || undefined,
      size_sq_m: data.size_sq_m ?? undefined,
      size_sq_f: data.size_sq_m ? Math.round(data.size_sq_m * 10.7639) : undefined,
      category: data.category,
      type: data.type || undefined,
      status: data.status,
      amenities: amenities.length > 0 ? amenities : undefined,
      coordinates:
        data.lat != null && data.lng != null
          ? { lat: Number(data.lat), lng: Number(data.lng) }
          : undefined,
    };
    mutation.mutate(payload);
  };

  if (!property) return null;

  return (
    <Dialog open={open} onOpenChange={v => !v && handleClose()}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Building2 size={18} style={{ color: 'var(--accent)' }} />
            Edit Property — {property.plot_number}
          </DialogTitle>
          <DialogDescription>
            Update the property details below. Fields marked * are required.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4 mt-2" noValidate>
          {/* Plot Number + Block */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="edit_plot_number">
                Plot Number <span className="text-danger">*</span>
              </Label>
              <Input
                id="edit_plot_number"
                placeholder="e.g. A101"
                aria-invalid={!!errors.plot_number}
                {...register('plot_number')}
              />
              {errors.plot_number && (
                <p className="text-xs text-danger">{errors.plot_number.message}</p>
              )}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="edit_block">Block</Label>
              <Input id="edit_block" placeholder="e.g. Block A" {...register('block')} />
            </div>
          </div>

          {/* Size */}
          <div className="space-y-1.5">
            <Label htmlFor="edit_size_sq_m">Size (m²)</Label>
            <Input
              id="edit_size_sq_m"
              type="number"
              step="0.01"
              placeholder="e.g. 72.5"
              {...register('size_sq_m')}
            />
            {errors.size_sq_m && <p className="text-xs text-danger">{errors.size_sq_m.message}</p>}
          </div>

          {/* Category */}
          <div className="space-y-1.5">
            <Label>
              Category <span className="text-danger">*</span>
            </Label>
            <div className="grid grid-cols-2 gap-2">
              {(['residential', 'commercial'] as const).map(cat => (
                <label
                  key={cat}
                  className="flex items-center gap-2 p-3 rounded-lg border border-border cursor-pointer transition-all duration-150 hover:border-accent has-[:checked]:border-accent has-[:checked]:bg-accent/10"
                >
                  <input type="radio" value={cat} className="sr-only" {...register('category')} />
                  <span className="text-base">{cat === 'residential' ? '🏠' : '🏢'}</span>
                  <span className="text-sm font-medium capitalize">{cat}</span>
                </label>
              ))}
            </div>
            {errors.category && <p className="text-xs text-danger">{errors.category.message}</p>}
          </div>

          {/* Type — only for residential */}
          {category === 'residential' && (
            <div className="space-y-1.5">
              <Label htmlFor="edit_type">Property Type</Label>
              <select id="edit_type" className="input-field" {...register('type')}>
                <option value="">Select type…</option>
                <option value="detached">Detached</option>
                <option value="semi-detached">Semi-Detached</option>
                <option value="apartment">Apartment</option>
              </select>
            </div>
          )}

          {/* Coordinates */}
          <div className="space-y-1.5">
            <Label>Coordinates (optional)</Label>
            <div className="grid grid-cols-2 gap-3">
              <Input
                type="number"
                step="any"
                placeholder="Latitude (e.g. -1.2921)"
                {...register('lat')}
              />
              <Input
                type="number"
                step="any"
                placeholder="Longitude (e.g. 36.8219)"
                {...register('lng')}
              />
            </div>
          </div>

          {/* Amenities */}
          <div className="space-y-1.5">
            <Label>Amenities</Label>
            <div className="flex gap-2">
              <Input
                placeholder="e.g. Parking, Garden, CCTV…"
                value={amenityInput}
                onChange={e => setAmenityInput(e.target.value)}
                onKeyDown={e => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addAmenity();
                  }
                }}
              />
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={addAmenity}
                className="flex-shrink-0"
              >
                <Plus size={14} />
              </Button>
            </div>
            {amenities.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mt-2">
                {amenities.map(a => (
                  <Badge key={a} variant="secondary" className="gap-1 pr-1">
                    {a}
                    <button
                      type="button"
                      onClick={() => removeAmenity(a)}
                      className="ml-0.5 hover:text-danger transition-colors"
                      aria-label={`Remove ${a}`}
                    >
                      <X size={10} />
                    </button>
                  </Badge>
                ))}
              </div>
            )}
          </div>

          {/* Status */}
          <div className="space-y-1.5">
            <Label htmlFor="edit_status">
              Status <span className="text-danger">*</span>
            </Label>
            <select id="edit_status" className="input-field" {...register('status')}>
              <option value="available">Available</option>
              <option value="occupied">Occupied</option>
              <option value="reserved">Reserved</option>
              <option value="maintenance">Maintenance</option>
            </select>
            {errors.status && <p className="text-xs text-danger">{errors.status.message}</p>}
          </div>

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <Button type="button" variant="outline" onClick={handleClose} className="flex-1">
              Cancel
            </Button>
            <Button type="submit" disabled={mutation.isPending} className="flex-1 gap-2">
              {mutation.isPending ? (
                <>
                  <Loader2 size={15} className="animate-spin" /> Saving…
                </>
              ) : (
                <>
                  <Save size={15} /> Save Changes
                </>
              )}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
