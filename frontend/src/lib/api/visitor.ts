/**
 * Visitor API — pre-registration and check-in/out
 */

import { apiClient } from './client';

export interface VisitorRegistrationPayload {
  visitor_name: string;
  visitor_phone?: string;
  visitor_id_type?: string;
  visitor_id_number?: string;
  purpose: string;
  expected_check_in: string;
  expected_check_out?: string;
}

export interface VisitorRegistrationResponse {
  id: number;
  visitor_name: string;
  visitor_phone?: string | null;
  visitor_id_type?: string | null;
  visitor_id_number?: string | null;
  purpose: string;
  host_member_id: string;
  expected_check_in: string;
  expected_check_out?: string | null;
  status: string;
  registered_by?: string | null;
  registered_at: string;
  created_at: string;
}

export function formatVisitorReference(registration: VisitorRegistrationResponse): string {
  const year = new Date(registration.registered_at).getFullYear();
  return `VIS-${year}-${String(registration.id).padStart(5, '0')}`;
}

export const visitorApi = {
  listPending(): Promise<VisitorRegistrationResponse[]> {
    return apiClient.get<VisitorRegistrationResponse[]>('/visitor/pending');
  },

  approve(registrationId: number): Promise<VisitorRegistrationResponse> {
    return apiClient.post<VisitorRegistrationResponse>(`/visitor/${registrationId}/approve`);
  },

  reject(registrationId: number): Promise<VisitorRegistrationResponse> {
    return apiClient.post<VisitorRegistrationResponse>(`/visitor/${registrationId}/reject`);
  },

  register(data: VisitorRegistrationPayload): Promise<VisitorRegistrationResponse> {
    return apiClient.post<VisitorRegistrationResponse>('/visitor/register', data);
  },

  checkIn(registrationId: number) {
    return apiClient.post(`/visitor/${registrationId}/check-in`);
  },

  checkOut(registrationId: number) {
    return apiClient.post(`/visitor/${registrationId}/check-out`);
  },
};

export default visitorApi;
