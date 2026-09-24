/**
 * Governance API — board meetings and resolutions
 */

import { apiClient } from './client';

export type BoardMeetingStatus = 'scheduled' | 'in_progress' | 'completed' | 'cancelled';
export type ResolutionStatus = 'proposed' | 'voting' | 'approved' | 'rejected' | 'draft';

export interface BoardMeeting {
  id: number;
  title: string;
  date: string;
  status: BoardMeetingStatus;
  meeting_type: string;
  location?: string | null;
  agenda: string[];
}

export interface Resolution {
  id: number;
  title: string;
  description: string;
  status: ResolutionStatus;
  votesFor: number;
  votesAgainst: number;
  votesAbstain: number;
  meeting_id?: number | null;
}

interface BackendMeeting {
  id: number;
  title: string;
  meeting_type: string;
  scheduled_at: string;
  location?: string | null;
  agenda?: string | null;
  status: string;
}

interface BackendResolution {
  id: number;
  meeting_id?: number | null;
  title: string;
  description?: string | null;
  status: string;
  votes_for: number;
  votes_against: number;
  votes_abstain: number;
}

/** Raw board-role row as returned by GET /governance/board-roles */
export interface BackendBoardRole {
  id: number;
  member_id: string;
  role_name: string;
  start_date?: string | null;
  end_date?: string | null;
  is_active?: boolean;
}

function mapMeetingStatus(status: string): BoardMeetingStatus {
  if (status === 'in_progress' || status === 'completed' || status === 'cancelled') {
    return status;
  }
  return 'scheduled';
}

function mapResolutionStatus(status: string): ResolutionStatus {
  if (status === 'voting' || status === 'approved' || status === 'rejected' || status === 'draft') {
    return status;
  }
  if (status === 'proposed') return 'draft';
  return 'voting';
}

function toBoardMeeting(meeting: BackendMeeting): BoardMeeting {
  const agendaItems = meeting.agenda
    ? meeting.agenda
        .split(/[\n,;]+/)
        .map(item => item.trim())
        .filter(Boolean)
    : [];

  return {
    id: meeting.id,
    title: meeting.title,
    date: meeting.scheduled_at,
    status: mapMeetingStatus(meeting.status),
    meeting_type: meeting.meeting_type,
    location: meeting.location,
    agenda: agendaItems,
  };
}

function toResolution(resolution: BackendResolution): Resolution {
  return {
    id: resolution.id,
    title: resolution.title,
    description: resolution.description ?? '',
    status: mapResolutionStatus(resolution.status),
    votesFor: resolution.votes_for,
    votesAgainst: resolution.votes_against,
    votesAbstain: resolution.votes_abstain,
    meeting_id: resolution.meeting_id,
  };
}

export const governanceApi = {
  async listMeetings(skip = 0, limit = 100): Promise<BoardMeeting[]> {
    const rows = await apiClient.get<BackendMeeting[]>('/governance/meetings', {
      params: { skip, limit },
    });
    return rows.map(toBoardMeeting);
  },

  async listResolutions(skip = 0, limit = 100): Promise<Resolution[]> {
    const rows = await apiClient.get<BackendResolution[]>('/governance/resolutions', {
      params: { skip, limit },
    });
    return rows.map(toResolution);
  },

  async getMeeting(id: number): Promise<BoardMeeting> {
    const row = await apiClient.get<BackendMeeting>(`/governance/meetings/${id}`);
    return toBoardMeeting(row);
  },

  async getResolution(id: number): Promise<Resolution> {
    const row = await apiClient.get<BackendResolution>(`/governance/resolutions/${id}`);
    return toResolution(row);
  },

  vote(resolutionId: number, memberId: string, vote: 'for' | 'against' | 'abstain') {
    return apiClient.post(`/governance/resolutions/${resolutionId}/vote`, {
      member_id: memberId,
      vote,
    });
  },

  listBoardRoles(skip = 0, limit = 100): Promise<BackendBoardRole[]> {
    return apiClient.get<BackendBoardRole[]>('/governance/board-roles', {
      params: { skip, limit },
    });
  },
};

/** @deprecated Use governanceApi */
export const boardApi = governanceApi;

export default governanceApi;
