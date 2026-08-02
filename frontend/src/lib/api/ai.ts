/**
 * AI API — EstateGPT chat and platform endpoints
 */

import { tokenStorage } from './client';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const API_V1 = `${API_BASE_URL}/api/v1`;

export interface ChatRequest {
  message: string;
  conversation_id?: number;
  use_rag?: boolean;
  stream?: boolean;
}

export interface ChatResponse {
  conversation_id: number;
  user_message: string;
  assistant_message: string;
  timestamp: string;
  tokens_used?: number;
}

async function aiRequest<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = tokenStorage.getAccess();
  const response = await fetch(`${API_V1}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const body = await response.json();
      detail = body.detail || body.message || detail;
    } catch {
      // ignore parse errors
    }
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
  }

  return response.json() as Promise<T>;
}

export const aiApi = {
  /** POST /api/v1/ai/chat — EstateGPT conversational assistant */
  chat(data: ChatRequest): Promise<ChatResponse> {
    return aiRequest<ChatResponse>('/ai/chat', {
      method: 'POST',
      body: JSON.stringify({
        message: data.message,
        conversation_id: data.conversation_id,
        use_rag: data.use_rag ?? true,
        stream: data.stream ?? false,
      }),
    });
  },

  /** GET /api/v1/ai/conversations */
  listConversations(skip = 0, limit = 20) {
    return aiRequest<{ items: unknown[]; total: number }>(
      `/ai/conversations?skip=${skip}&limit=${limit}`
    );
  },

  /** POST /api/v1/ai/clear-context */
  clearContext() {
    return aiRequest<void>('/ai/clear-context', { method: 'POST' });
  },
};

export default aiApi;
