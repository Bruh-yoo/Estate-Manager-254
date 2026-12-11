import { apiClient } from './client';

export interface AuditLogEntry {
  id: number;
  user_id: string | null;
  estate_id: number | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  ip_address: string | null;
  request_id: string | null;
  risk_score: number;
  previous_hash: string | null;
  entry_hash: string | null;
  created_at: string | null;
}

export interface AuditLogsResponse {
  items: AuditLogEntry[];
  total: number;
  skip: number;
  limit: number;
}

export interface VerifyChainResponse {
  valid: boolean;
  verification_mode: string;
  entries_checked: number;
  genesis_hash: string;
}

export const auditApi = {
  listLogs(params?: { action?: string; resource_type?: string; skip?: number; limit?: number }) {
    const query = new URLSearchParams();
    if (params?.action) query.set('action', params.action);
    if (params?.resource_type) query.set('resource_type', params.resource_type);
    if (params?.skip !== undefined) query.set('skip', String(params.skip));
    if (params?.limit !== undefined) query.set('limit', String(params.limit));
    const qs = query.toString();
    return apiClient.get<AuditLogsResponse>(`/audit/logs${qs ? `?${qs}` : ''}`);
  },

  verifyChain(limit = 5000) {
    return apiClient.get<VerifyChainResponse>(
      `/audit/verify-chain?limit=${encodeURIComponent(String(limit))}`
    );
  },
};
