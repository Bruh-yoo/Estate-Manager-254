/**
 * Security API — incidents, cameras, gate entries
 */

import { apiClient } from './client';

export type IncidentSeverity = 'critical' | 'high' | 'medium' | 'low';
export type CameraUiStatus = 'online' | 'offline' | 'maintenance' | 'recording';

export interface SecurityIncident {
  id: number;
  type: string;
  severity: IncidentSeverity;
  description: string;
  location: string;
  status: string;
  occurred_at?: string;
}

export interface VisitorLog {
  id: number;
  visitor_name: string;
  host_unit: string;
  purpose: string;
  vehicle_reg?: string | null;
  status: 'checked_in' | 'checked_out' | 'denied';
  check_in: string;
}

export interface CCTVCamera {
  id: number;
  name: string;
  location: string;
  status: CameraUiStatus;
}

interface BackendIncident {
  id: number;
  incident_type: string;
  severity: IncidentSeverity;
  description: string;
  location: string;
  status: string;
  occurred_at?: string;
}

interface BackendCamera {
  id: number;
  name: string;
  location: string;
  status: string;
}

interface BackendGateEntry {
  id: number;
  member_id?: string | null;
  vehicle_number?: string | null;
  entry_time: string;
  exit_time?: string | null;
  is_inbound?: boolean;
}

function mapCameraStatus(status: string): CameraUiStatus {
  if (status === 'inactive') return 'offline';
  if (status === 'maintenance') return 'maintenance';
  if (status === 'recording') return 'recording';
  return 'online';
}

function toIncident(row: BackendIncident): SecurityIncident {
  return {
    id: row.id,
    type: row.incident_type,
    severity: row.severity,
    description: row.description,
    location: row.location,
    status: row.status,
    occurred_at: row.occurred_at,
  };
}

function toCamera(row: BackendCamera): CCTVCamera {
  return {
    id: row.id,
    name: row.name,
    location: row.location,
    status: mapCameraStatus(row.status),
  };
}

function toVisitorLog(row: BackendGateEntry): VisitorLog {
  const checkedOut = Boolean(row.exit_time);
  return {
    id: row.id,
    visitor_name: row.member_id ? `Member ${String(row.member_id).slice(0, 8)}` : 'Visitor',
    host_unit: row.is_inbound === false ? 'Exit' : 'Gate',
    purpose: row.is_inbound === false ? 'Departure' : 'Entry',
    vehicle_reg: row.vehicle_number,
    status: checkedOut ? 'checked_out' : 'checked_in',
    check_in: row.entry_time,
  };
}

export const securityApi = {
  async listIncidents(skip = 0, limit = 100): Promise<SecurityIncident[]> {
    const rows = await apiClient.get<BackendIncident[]>('/security/incidents', {
      params: { skip, limit },
    });
    return rows.map(toIncident);
  },

  async listCameras(skip = 0, limit = 100): Promise<CCTVCamera[]> {
    const rows = await apiClient.get<BackendCamera[]>('/security/cameras', {
      params: { skip, limit },
    });
    return rows.map(toCamera);
  },

  async listVisitors(skip = 0, limit = 100): Promise<VisitorLog[]> {
    const rows = await apiClient.get<BackendGateEntry[]>('/security/gate/entries', {
      params: { skip, limit },
    });
    return rows.map(toVisitorLog);
  },

  createIncident(data: {
    incident_type: string;
    severity: IncidentSeverity;
    location: string;
    description: string;
    occurred_at: string;
  }) {
    return apiClient.post('/security/incidents', data);
  },

  listGateEntries(skip = 0, limit = 100) {
    return apiClient.get<BackendGateEntry[]>('/security/gate/entries', {
      params: { skip, limit },
    });
  },
};

export default securityApi;
