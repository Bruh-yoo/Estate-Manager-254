/**
 * Payments API — member payment records
 */

import { apiClient } from './client';
import type { PaymentCreate, PaymentResponse } from '@/types';

function normalizePayment(raw: Record<string, unknown>): PaymentResponse {
  return {
    id: Number(raw.id),
    member_id: String(raw.member_id),
    contribution_id: raw.contribution_id != null ? Number(raw.contribution_id) : null,
    amount: Number(raw.amount),
    payment_date: String(raw.payment_date).slice(0, 10),
    payment_method: raw.payment_method as PaymentResponse['payment_method'],
    reference: raw.reference ? String(raw.reference) : null,
    status: (raw.status as PaymentResponse['status']) ?? 'completed',
  };
}

export const paymentsApi = {
  async list(skip = 0, limit = 100): Promise<PaymentResponse[]> {
    const rows = await apiClient.get<Record<string, unknown>[]>('/payments', {
      params: { skip, limit },
    });
    return rows.map(normalizePayment);
  },

  async getById(id: number): Promise<PaymentResponse> {
    const row = await apiClient.get<Record<string, unknown>>(`/payments/${id}`);
    return normalizePayment(row);
  },

  create(data: PaymentCreate): Promise<PaymentResponse> {
    return apiClient.post<Record<string, unknown>>('/payments', data).then(normalizePayment);
  },

  delete(id: number): Promise<void> {
    return apiClient.delete<void>(`/payments/${id}`);
  },

  async getByMember(memberId: string, skip = 0, limit = 100): Promise<PaymentResponse[]> {
    const rows = await this.list(skip, limit);
    return rows.filter((row) => row.member_id === memberId);
  },

  processMpesa(data: PaymentCreate & { phone_number?: string }) {
    return apiClient.post<PaymentResponse>('/payments/mpesa', data);
  },

  getStatus(reference: string) {
    return apiClient.get<{ status: string; reference: string }>(`/payments/status/${reference}`);
  },
};

export default paymentsApi;
