/**
 * Contributions API — levy/contribution records
 */

import { apiClient } from './client';
import type { ContributionPlan, ContributionResponse } from '@/types';

export type ContributionCreatePayload = {
  member_id: string;
  plot_id: number;
  plan_id?: number;
  due_date: string;
  amount_due: number;
  amount_paid?: number;
  penalty_applied?: number;
  carry_forward?: number;
  status?: string;
  reference_number?: string;
};

export type ContributionUpdatePayload = Partial<ContributionCreatePayload>;

function normalizeContribution(raw: Record<string, unknown>): ContributionResponse {
  return {
    id: Number(raw.id),
    plan_id: raw.plan_id != null ? Number(raw.plan_id) : null,
    plot_id: Number(raw.plot_id),
    member_id: String(raw.member_id),
    due_date: String(raw.due_date).slice(0, 10),
    amount_due: Number(raw.amount_due),
    amount_paid: Number(raw.amount_paid ?? 0),
    penalty_applied: Number(raw.penalty_applied ?? 0),
    carry_forward: Number(raw.carry_forward ?? 0),
    status: String(raw.status ?? 'pending'),
    reference_number: raw.reference_number ? String(raw.reference_number) : null,
  };
}

export const contributionsApi = {
  async list(skip = 0, limit = 100): Promise<ContributionResponse[]> {
    const rows = await apiClient.get<Record<string, unknown>[]>('/contributions', {
      params: { skip, limit },
    });
    return rows.map(normalizeContribution);
  },

  async getById(id: number): Promise<ContributionResponse> {
    const row = await apiClient.get<Record<string, unknown>>(`/contributions/${id}`);
    return normalizeContribution(row);
  },

  create(data: ContributionCreatePayload): Promise<ContributionResponse> {
    return apiClient
      .post<Record<string, unknown>>('/contributions', data)
      .then(normalizeContribution);
  },

  update(id: number, data: ContributionUpdatePayload): Promise<ContributionResponse> {
    return apiClient
      .put<Record<string, unknown>>(`/contributions/${id}`, data)
      .then(normalizeContribution);
  },

  delete(id: number): Promise<void> {
    return apiClient.delete<void>(`/contributions/${id}`);
  },

  async getByMember(memberId: string, skip = 0, limit = 100): Promise<ContributionResponse[]> {
    const rows = await this.list(skip, limit);
    return rows.filter(row => row.member_id === memberId);
  },

  listPlans(): Promise<ContributionPlan[]> {
    return apiClient.get<ContributionPlan[]>('/contributions/plans').catch(() => []);
  },

  getPlanById(id: number): Promise<ContributionPlan> {
    return apiClient.get<ContributionPlan>(`/contributions/plans/${id}`);
  },
};

export default contributionsApi;
