/**
 * Maintenance API — requests and work orders
 */

import { apiClient } from './client';
import type { WorkOrder, WorkOrderPriority, WorkOrderStatus } from '@/types';

interface BackendWorkOrder {
  id: number;
  request_id?: number | null;
  plot_id: number;
  vendor_id?: number | null;
  title: string;
  description?: string | null;
  priority?: string | null;
  status: string;
  assigned_at?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  cost?: number | null;
  created_at: string;
  updated_at: string;
}

interface BackendMaintenanceRequest {
  id: number;
  plot_id: number;
  member_id?: string | null;
  category: string;
  priority?: string | null;
  title: string;
  description?: string | null;
  status: string;
  created_at: string;
}

export type WorkOrderCreatePayload = {
  plot_id: number;
  title: string;
  description?: string;
  priority?: string;
  request_id?: number;
  vendor_id?: number;
};

export type MaintenanceRequestCreatePayload = {
  plot_id: number;
  member_id?: string;
  category: string;
  priority?: string;
  title: string;
  description?: string;
};

function mapPriority(priority?: string | null): WorkOrderPriority {
  switch (priority) {
    case 'urgent':
    case 'critical':
      return 'critical';
    case 'high':
      return 'high';
    case 'low':
      return 'low';
    default:
      return 'medium';
  }
}

function mapStatus(status: string): WorkOrderStatus {
  switch (status) {
    case 'pending':
    case 'submitted':
      return 'new';
    case 'assigned':
      return 'assigned';
    case 'in_progress':
      return 'in_progress';
    case 'pending_approval':
      return 'pending_approval';
    case 'completed':
    case 'closed':
      return 'closed';
    case 'cancelled':
      return 'cancelled';
    default:
      return 'new';
  }
}

function toWorkOrder(row: BackendWorkOrder): WorkOrder {
  const createdDate = row.created_at.slice(0, 10);
  const targetDate = (row.assigned_at ?? row.started_at ?? row.created_at).slice(0, 10);
  const categoryMatch = row.title.match(/^\[([^\]]+)\]/);
  const category = categoryMatch?.[1] ?? 'General Maintenance';

  return {
    id: String(row.id),
    woNumber: `WO-${row.created_at.slice(0, 4)}-${String(row.id).padStart(4, '0')}`,
    unitId: String(row.plot_id),
    unitNumber: `Plot ${row.plot_id}`,
    category,
    description: row.description ?? row.title,
    priority: mapPriority(row.priority),
    status: mapStatus(row.status),
    createdDate,
    targetDate,
    closedDate: row.completed_at?.slice(0, 10),
    estimatedCost: row.cost ?? 0,
    actualCost: row.completed_at ? (row.cost ?? undefined) : undefined,
    reportedBy: 'Estate Member',
  };
}

export const maintenanceApi = {
  async listWorkOrders(skip = 0, limit = 100, status?: string): Promise<WorkOrder[]> {
    const params: Record<string, string | number> = { skip, limit };
    if (status) params.status = status;
    const rows = await apiClient.get<BackendWorkOrder[]>('/maintenance/work-orders', { params });
    return rows.map(toWorkOrder);
  },

  createWorkOrder(data: WorkOrderCreatePayload): Promise<WorkOrder> {
    return apiClient.post<BackendWorkOrder>('/maintenance/work-orders', data).then(toWorkOrder);
  },

  updateWorkOrder(
    id: number,
    data: Partial<WorkOrderCreatePayload & { status?: string }>
  ): Promise<WorkOrder> {
    return apiClient
      .put<BackendWorkOrder>(`/maintenance/work-orders/${id}`, data)
      .then(toWorkOrder);
  },

  async listRequests(skip = 0, limit = 100): Promise<BackendMaintenanceRequest[]> {
    return apiClient.get<BackendMaintenanceRequest[]>('/maintenance/requests', {
      params: { skip, limit },
    });
  },

  createRequest(data: MaintenanceRequestCreatePayload): Promise<BackendMaintenanceRequest> {
    return apiClient.post<BackendMaintenanceRequest>('/maintenance/requests', data);
  },
};

export default maintenanceApi;
