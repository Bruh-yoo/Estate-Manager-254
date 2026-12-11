import { apiClient } from './client';
import type { EstateProfile } from './estates';

export interface AdminUser {
  id: string;
  email: string;
  phone: string | null;
  first_name: string;
  last_name: string;
  is_active: boolean;
  is_verified: boolean;
  mfa_enabled: boolean;
  estate_id: number | null;
  roles: string[];
  last_login: string | null;
  created_at: string | null;
}

export interface AdminUsersResponse {
  items: AdminUser[];
  total: number;
  skip: number;
  limit: number;
}

export interface AdminRole {
  id: number;
  name: string;
  description: string | null;
  permissions: Record<string, unknown>;
  is_system_role: boolean;
  assignable: boolean;
}

export interface EstateSettingsUpdatePayload {
  name?: string;
  description?: string;
  display_name?: string;
  tagline?: string;
  logo_url?: string;
}

export const adminApi = {
  listUsers(params?: { search?: string; skip?: number; limit?: number }) {
    const query = new URLSearchParams();
    if (params?.search) query.set('search', params.search);
    if (params?.skip !== undefined) query.set('skip', String(params.skip));
    if (params?.limit !== undefined) query.set('limit', String(params.limit));
    const qs = query.toString();
    return apiClient.get<AdminUsersResponse>(`/admin/users${qs ? `?${qs}` : ''}`);
  },

  updateUserStatus(userId: string, is_active: boolean) {
    return apiClient.patch<{ status: string; user: AdminUser }>(
      `/admin/users/${encodeURIComponent(userId)}/status`,
      { is_active }
    );
  },

  updateUserRoles(userId: string, roles: string[]) {
    return apiClient.put<{ status: string; user: AdminUser }>(
      `/admin/users/${encodeURIComponent(userId)}/roles`,
      { roles }
    );
  },

  listRoles() {
    return apiClient.get<{ items: AdminRole[] }>('/admin/roles');
  },

  getEstateSettings() {
    return apiClient.get<{ status: string; estate: EstateProfile }>('/admin/estate');
  },

  updateEstateSettings(payload: EstateSettingsUpdatePayload) {
    return apiClient.patch<{ status: string; estate: EstateProfile }>(
      '/admin/estate/settings',
      payload
    );
  },
};
