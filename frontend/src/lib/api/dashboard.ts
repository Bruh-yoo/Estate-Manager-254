/**
 * Estate manager dashboard KPIs — live backend counts
 */

import { apiClient } from './client';

export interface DashboardActivityItem {
  id: string;
  kind: string;
  message: string;
  occurred_at: string;
  href: string;
}

export interface DashboardKPIs {
  estate_id?: number | null;
  contributions_as_of?: string | null;

  total_plots: number;
  sold_plots: number;
  vacant_plots: number;
  resident_plots: number;
  non_resident_plots: number;
  inventory_occupied_rate: number;
  live_in_rate: number;

  active_members: number;
  resident_members: number;
  non_resident_members: number;
  active_tenants: number;

  open_work_orders: number;
  critical_work_orders: number;
  high_priority_work_orders: number;

  visitors_today: number;
  visitors_checked_in: number;
  visitors_pending: number;

  leases_expiring_30d: number;
  expiring_lease_summary?: string | null;

  recent_activity: DashboardActivityItem[];
}

export const dashboardApi = {
  getKpis(): Promise<DashboardKPIs> {
    return apiClient.get<DashboardKPIs>('/dashboard/kpis');
  },
};
