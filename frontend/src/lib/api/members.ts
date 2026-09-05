/**
 * Members API — estate member CRUD
 */

import { apiClient } from './client';
import type { MemberCreate, MemberDetailResponse, MemberResponse } from '@/types';

export interface MemberListParams {
  skip?: number;
  limit?: number;
}

export type MemberUpdatePayload = Partial<
  Omit<MemberCreate, 'id'> & {
    membership_end?: string | null;
  }
>;

export const membersApi = {
  list(params: MemberListParams = {}): Promise<MemberResponse[]> {
    const { skip = 0, limit = 100 } = params;
    return apiClient.get<MemberResponse[]>('/members', {
      params: { skip, limit },
    });
  },

  getById(id: string): Promise<MemberDetailResponse> {
    return apiClient.get<MemberDetailResponse>(`/members/${id}`);
  },

  create(data: MemberCreate): Promise<MemberResponse> {
    return apiClient.post<MemberResponse>('/members', data);
  },

  update(id: string, data: MemberUpdatePayload): Promise<MemberResponse> {
    return apiClient.put<MemberResponse>(`/members/${id}`, data);
  },

  delete(id: string): Promise<void> {
    return apiClient.delete<void>(`/members/${id}`);
  },

  search(memberNumber: string): Promise<MemberResponse[]> {
    return apiClient
      .get<MemberResponse[]>('/members', {
        params: { skip: 0, limit: 20 },
      })
      .then(members =>
        members.filter(member =>
          member.member_number.toLowerCase().includes(memberNumber.toLowerCase())
        )
      );
  },
};

export default membersApi;
