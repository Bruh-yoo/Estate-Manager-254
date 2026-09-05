/**
 * Communications API — messages and templates
 */

import { apiClient } from './client';

export interface CommunicationsMessage {
  id: number;
  recipient_id: string;
  sender_id: string;
  message_type: string;
  channel: string;
  subject?: string | null;
  content: string;
  status: string;
  sent_at?: string | null;
  delivered_at?: string | null;
  read_at?: string | null;
  retry_count: number;
  error_message?: string | null;
  created_at: string;
}

export interface CommunicationsMessageCreate {
  recipient_id: string;
  message_type: string;
  channel: string;
  subject?: string;
  content: string;
}

export interface CommunicationsTemplate {
  id: number;
  name: string;
  template_type: string;
  channel: string;
  subject?: string | null;
  content: string;
  created_at: string;
}

export const communicationsApi = {
  listMessages(params?: {
    channel?: string;
    status?: string;
    skip?: number;
    limit?: number;
  }): Promise<{ items: CommunicationsMessage[]; total: number }> {
    return apiClient.get('/communications/messages', {
      params: {
        skip: params?.skip ?? 0,
        limit: params?.limit ?? 100,
        ...(params?.channel ? { channel: params.channel } : {}),
        ...(params?.status ? { status: params.status } : {}),
      },
    });
  },

  send(data: CommunicationsMessageCreate): Promise<CommunicationsMessage> {
    return apiClient.post('/communications/send', data);
  },

  createTemplate(data: {
    name: string;
    template_type: string;
    channel: string;
    content: string;
    subject?: string;
  }): Promise<CommunicationsTemplate> {
    return apiClient.post('/communications/templates', data);
  },
};

export default communicationsApi;
