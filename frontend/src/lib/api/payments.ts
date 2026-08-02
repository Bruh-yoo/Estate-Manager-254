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

  processMpesa(data: {
    member_id: string;
    amount: number;
    phone_number: string;
    contribution_id?: number;
    account_reference?: string;
    description?: string;
  }) {
    return apiClient.post<{
      payment_id: number;
      mpesa_transaction_id: number;
      checkout_request_id: string;
      merchant_request_id: string;
      status: string;
      message: string;
      simulated: boolean;
    }>('/payments/mpesa/stk-push', data);
  },

  getMpesaStatus(checkoutRequestId: string) {
    return apiClient.get<{
      checkout_request_id: string;
      payment_id?: number;
      status: string;
      result_code?: number;
      result_description?: string;
      mpesa_receipt_number?: string;
      amount?: number;
      phone_number?: string;
    }>(`/payments/mpesa/status/${checkoutRequestId}`);
  },

  getStatus(reference: string) {
    return apiClient.get<{ status: string; reference: string }>(`/payments/status/${reference}`);
  },
};

export default paymentsApi;
