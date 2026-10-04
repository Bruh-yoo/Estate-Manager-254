/**
 * AI API — EstateGPT, agents, insights, and knowledge base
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

export interface AgentInfo {
  id: string;
  name: string;
  description: string;
  category: string;
  color: string;
}

export interface AgentStatusResponse {
  status: string;
  active_count: number;
  agents: AgentInfo[];
}

export interface AgentRunResponse {
  status: string;
  agent_id: string;
  result: Record<string, unknown>;
  ran_at: string;
}

export interface InsightItem {
  id: string;
  type: 'warning' | 'info' | 'success' | 'danger';
  title: string;
  description: string;
  action: string;
  category: string;
  severity?: string;
}

export interface InsightsResponse {
  status: string;
  insights: InsightItem[];
  kpis: {
    ai_score: number;
    risk_level: string;
    insight_count: number;
    automation_tasks: number;
  };
}

export interface KnowledgeDocument {
  doc_id: string;
  title: string;
  category: string;
  source: string;
  chunks: number;
  preview: string;
}

export interface KnowledgeUploadRequest {
  title: string;
  content: string;
  category?: string;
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

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const aiApi = {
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

  listConversations(skip = 0, limit = 20) {
    return aiRequest<{ items: unknown[]; total: number }>(
      `/ai/conversations?skip=${skip}&limit=${limit}`
    );
  },

  clearContext() {
    return aiRequest<void>('/ai/clear-context', { method: 'POST' });
  },

  getAgentsStatus(): Promise<AgentStatusResponse> {
    return aiRequest<AgentStatusResponse>('/ai/agents/status');
  },

  runAgent(agentId: string, params?: Record<string, unknown>): Promise<AgentRunResponse> {
    return aiRequest<AgentRunResponse>(`/ai/agents/${agentId}/run`, {
      method: 'POST',
      body: JSON.stringify({ params: params ?? {} }),
    });
  },

  getAccountingPrinciples() {
    return aiRequest<{ status: string; principles: Array<{ id: string; name: string; summary: string }> }>(
      '/ai/accounting/principles'
    );
  },

  runAccountingControls(asOfDate?: string) {
    return aiRequest<{ status: string; as_of_date: string; controls: Record<string, unknown> }>(
      '/ai/accounting/controls',
      {
        method: 'POST',
        body: JSON.stringify({ as_of_date: asOfDate ?? null }),
      }
    );
  },

  reviewAccountingBooks(asOfDate?: string) {
    return aiRequest<{ status: string; as_of_date: string; review: Record<string, unknown> }>(
      '/ai/accounting/review',
      {
        method: 'POST',
        body: JSON.stringify({ as_of_date: asOfDate ?? null }),
      }
    );
  },

  reviewJournalEntry(entry: {
    description?: string;
    lines: Array<{ account_code?: string; debit?: number; credit?: number }>;
  }) {
    return aiRequest<{ status: string; review: Record<string, unknown> }>(
      '/ai/accounting/journal-entry',
      {
        method: 'POST',
        body: JSON.stringify(entry),
      }
    );
  },

  getPeriodCloseChecklist(periodLabel: string, asOfDate?: string) {
    return aiRequest<{
      status: string;
      period_label: string;
      as_of_date: string;
      close_plan: Record<string, unknown>;
    }>('/ai/accounting/period-close', {
      method: 'POST',
      body: JSON.stringify({ period_label: periodLabel, as_of_date: asOfDate ?? null }),
    });
  },

  getInsights(): Promise<InsightsResponse> {
    return aiRequest<InsightsResponse>('/ai/insights');
  },

  uploadKnowledge(data: KnowledgeUploadRequest) {
    return aiRequest<{ status: string; doc_id: string; chunks_indexed: number; title: string }>(
      '/ai/knowledge/upload',
      {
        method: 'POST',
        body: JSON.stringify({
          title: data.title,
          content: data.content,
          category: data.category ?? 'general',
        }),
      }
    );
  },

  listKnowledgeDocuments() {
    return aiRequest<{ status: string; total: number; documents: KnowledgeDocument[] }>(
      '/ai/knowledge/documents'
    );
  },

  searchKnowledge(query: string, categories?: string[]) {
    const params = new URLSearchParams({ query });
    if (categories?.length) {
      categories.forEach(category => params.append('categories', category));
    }
    return aiRequest<{
      status: string;
      answer: string;
      confidence: number;
      sources: Array<{ content: string; metadata: Record<string, unknown> }>;
      results: unknown[];
    }>(`/ai/knowledge/search?${params.toString()}`, { method: 'POST' });
  },
};

export default aiApi;
