'use client';
import React, { useState, useRef, useEffect, useCallback } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Bot,
  Cpu,
  Send,
  Paperclip,
  TrendingUp,
  Shield,
  Wrench,
  DollarSign,
  CheckCircle,
  AlertCircle,
  Zap,
  Brain,
  FileSpreadsheet,
  Calculator,
  ChevronRight,
  Sparkles,
  Database,
  Upload,
  Loader2,
  BookOpen,
} from 'lucide-react';
import type { AgentInfo, InsightItem, KnowledgeDocument } from '@/lib/api/ai';

const TABS = ['EstateGPT', 'AI Agents', 'Insights'] as const;
type Tab = (typeof TABS)[number];

const AGENT_ICONS: Record<
  string,
  React.ComponentType<{ size?: number; style?: React.CSSProperties }>
> = {
  finance: DollarSign,
  accounting: Calculator,
  security: Shield,
  maintenance: Wrench,
  compliance: CheckCircle,
  collections: TrendingUp,
  data_quality: Database,
};

const INSIGHT_COLORS: Record<string, string> = {
  warning: '#F9B233',
  info: '#2DB7FF',
  success: '#45D15A',
  danger: '#FF5252',
};

const SUGGESTED_PROMPTS = [
  'Show me the top 10 members with outstanding arrears',
  'Generate a monthly collection performance report',
  'Which maintenance jobs are overdue this week?',
  'Summarise security incidents from the last 30 days',
  'What is the current occupancy rate by block?',
  'Forecast cash flow for the next 3 months',
];

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  typing?: boolean;
}

function TypingDots() {
  return (
    <div className="flex items-center gap-1 px-1">
      {[0, 1, 2].map(i => (
        <motion.div
          key={i}
          className="w-2 h-2 rounded-full"
          style={{ backgroundColor: '#45D15A' }}
          animate={{ scale: [1, 1.4, 1], opacity: [0.5, 1, 0.5] }}
          transition={{ duration: 0.8, repeat: Infinity, delay: i * 0.2 }}
        />
      ))}
    </div>
  );
}

function EstateGPTTab() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: '0',
      role: 'assistant',
      content:
        "Hello! I'm **EstateGPT**, your AI assistant for Estate Manager. I can help you with member data, financial reports, maintenance schedules, security insights, and much more.\n\nWhat would you like to know today?",
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [conversationId, setConversationId] = useState<number | undefined>();
  const [error, setError] = useState<string | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || isTyping) return;

    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: text,
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsTyping(true);
    setError(null);

    const typingMsg: ChatMessage = {
      id: 'typing',
      role: 'assistant',
      content: '',
      timestamp: new Date(),
      typing: true,
    };
    setMessages(prev => [...prev, typingMsg]);

    try {
      const { aiApi } = await import('@/lib/api/ai');
      const response = await aiApi.chat({
        message: text,
        conversation_id: conversationId,
        use_rag: true,
      });

      setConversationId(response.conversation_id);
      setIsTyping(false);
      setMessages(prev =>
        prev
          .filter(m => m.id !== 'typing')
          .concat({
            id: (Date.now() + 1).toString(),
            role: 'assistant',
            content: response.assistant_message,
            timestamp: new Date(response.timestamp),
          })
      );
    } catch (err) {
      setIsTyping(false);
      const message = err instanceof Error ? err.message : 'Unable to reach EstateGPT';
      setError(message);
      setMessages(prev =>
        prev
          .filter(m => m.id !== 'typing')
          .concat({
            id: (Date.now() + 1).toString(),
            role: 'assistant',
            content: `I couldn't reach the AI service right now.\n\n**Error:** ${message}\n\nPlease check that you're signed in and that \`OPENAI_API_KEY\` is configured on the backend.`,
            timestamp: new Date(),
          })
      );
    }
  };

  const handleKnowledgeFile = async (file: File) => {
    try {
      const { aiApi } = await import('@/lib/api/ai');
      const content = await file.text();
      await aiApi.uploadKnowledge({
        title: file.name,
        content,
        category: 'general',
      });
      setMessages(prev =>
        prev.concat({
          id: Date.now().toString(),
          role: 'assistant',
          content: `**Knowledge uploaded:** ${file.name}\n\nThis document is now indexed in the knowledge base and EstateGPT can use it in future answers.`,
          timestamp: new Date(),
        })
      );
      setShowUpload(false);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Upload failed';
      setMessages(prev =>
        prev.concat({
          id: Date.now().toString(),
          role: 'assistant',
          content: `Knowledge upload failed: ${message}`,
          timestamp: new Date(),
        })
      );
    }
  };

  const renderContent = (content: string) => {
    return content.split('\n').map((line, i) => {
      if (line.startsWith('**') && line.endsWith('**')) {
        return (
          <p key={i} className="font-bold text-white mt-2 mb-1">
            {line.replace(/\*\*/g, '')}
          </p>
        );
      }
      if (line.startsWith('- ') || line.startsWith('* ')) {
        return (
          <p key={i} className="text-white/80 text-sm ml-2">
            • {line.slice(2)}
          </p>
        );
      }
      if (/^\d+\./.test(line)) {
        return (
          <p key={i} className="text-white/80 text-sm">
            {line}
          </p>
        );
      }
      if (line.includes('**')) {
        const parts = line.split('**');
        return (
          <p key={i} className="text-white/80 text-sm">
            {parts.map((p, j) =>
              j % 2 === 1 ? (
                <strong key={j} className="text-white">
                  {p}
                </strong>
              ) : (
                p
              )
            )}
          </p>
        );
      }
      if (
        line.startsWith('📊') ||
        line.startsWith('✅') ||
        line.startsWith('⚠️') ||
        line.startsWith('*')
      ) {
        return (
          <p key={i} className="text-white/70 text-sm italic">
            {line}
          </p>
        );
      }
      return line ? (
        <p key={i} className="text-white/80 text-sm">
          {line}
        </p>
      ) : (
        <div key={i} className="h-1" />
      );
    });
  };

  return (
    <div className="flex flex-col h-[calc(100vh-220px)] min-h-[500px]">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto scrollbar-thin space-y-4 pr-1 pb-4">
        {messages.map(msg => (
          <motion.div
            key={msg.id}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.25 }}
            className={`flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
          >
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${msg.role === 'assistant' ? '' : 'bg-white/10'}`}
              style={
                msg.role === 'assistant'
                  ? { background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }
                  : {}
              }
            >
              {msg.role === 'assistant' ? (
                <Bot size={16} className="text-white" />
              ) : (
                <span className="text-xs font-bold text-white">U</span>
              )}
            </div>
            <div
              className={`max-w-[75%] rounded-2xl px-4 py-3 ${msg.role === 'user' ? 'rounded-tr-sm' : 'rounded-tl-sm'}`}
              style={{
                backgroundColor: msg.role === 'user' ? 'rgba(69,209,90,0.2)' : '#10291D',
                border: '1px solid rgba(255,255,255,0.06)',
              }}
            >
              {msg.typing ? (
                <TypingDots />
              ) : (
                <div className="space-y-0.5">{renderContent(msg.content)}</div>
              )}
              {!msg.typing && (
                <p className="text-xs text-white/25 mt-2">
                  {msg.timestamp.toLocaleTimeString('en-KE', {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </p>
              )}
            </div>
          </motion.div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Suggested Prompts */}
      {messages.length <= 2 && (
        <div className="flex flex-wrap gap-2 py-3">
          {SUGGESTED_PROMPTS.slice(0, 4).map(p => (
            <button
              key={p}
              onClick={() => sendMessage(p)}
              className="text-xs px-3 py-1.5 rounded-full border transition-all hover:border-green-400/50"
              style={{
                backgroundColor: 'rgba(69,209,90,0.08)',
                borderColor: 'rgba(69,209,90,0.2)',
                color: 'rgba(255,255,255,0.7)',
              }}
            >
              {p}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div
        className="flex items-end gap-2 pt-3"
        style={{ borderTop: '1px solid rgba(255,255,255,0.08)' }}
      >
        <div
          className="flex-1 flex items-end gap-2 rounded-xl px-4 py-3"
          style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }}
        >
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage(input);
              }
            }}
            placeholder="Ask EstateGPT anything about your estate..."
            rows={1}
            className="flex-1 bg-transparent text-sm text-white placeholder-white/30 resize-none outline-none"
            style={{ maxHeight: '120px' }}
          />
          <div className="flex items-center gap-1 flex-shrink-0">
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,.md,.csv,.json,.pdf,text/*"
              className="hidden"
              onChange={e => {
                const file = e.target.files?.[0];
                if (file) void handleKnowledgeFile(file);
                e.target.value = '';
              }}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="p-1.5 rounded-lg text-white/30 hover:text-white/60 transition-colors"
              title="Upload to knowledge base"
            >
              <Paperclip size={16} />
            </button>
            <button
              type="button"
              onClick={() => setShowUpload(v => !v)}
              className="p-1.5 rounded-lg text-white/30 hover:text-white/60 transition-colors"
              title="Paste document text"
            >
              <FileSpreadsheet size={16} />
            </button>
          </div>
        </div>
        <motion.button
          whileTap={{ scale: 0.9 }}
          onClick={() => sendMessage(input)}
          disabled={!input.trim() || isTyping}
          className="w-11 h-11 rounded-xl flex items-center justify-center transition-all disabled:opacity-40"
          style={{ background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }}
        >
          <Send size={16} className="text-white" />
        </motion.button>
      </div>
      {showUpload && <KnowledgeUploadForm onUploaded={() => setShowUpload(false)} />}
      {error && <p className="text-xs text-red-400 mt-2">{error}</p>}
    </div>
  );
}

function KnowledgeUploadForm({ onUploaded }: { onUploaded: () => void }) {
  const [title, setTitle] = useState('');
  const [category, setCategory] = useState('general');
  const [content, setContent] = useState('');
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const submit = async () => {
    if (!title.trim() || content.trim().length < 10) return;
    setUploading(true);
    setMessage(null);
    try {
      const { aiApi } = await import('@/lib/api/ai');
      const result = await aiApi.uploadKnowledge({ title, content, category });
      setMessage(`Indexed ${result.chunks_indexed} chunk(s) for "${result.title}".`);
      setTitle('');
      setContent('');
      onUploaded();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <Card className="border-0 mt-3" style={{ backgroundColor: '#10291D' }}>
      <CardContent className="p-4 space-y-3">
        <div className="flex items-center gap-2 text-white text-sm font-semibold">
          <Upload size={16} /> Upload Knowledge Document
        </div>
        <input
          value={title}
          onChange={e => setTitle(e.target.value)}
          placeholder="Document title (e.g. Estate Bylaws 2026)"
          className="w-full rounded-lg px-3 py-2 text-sm bg-black/20 text-white border border-white/10 outline-none"
        />
        <select
          value={category}
          onChange={e => setCategory(e.target.value)}
          className="w-full rounded-lg px-3 py-2 text-sm bg-black/20 text-white border border-white/10 outline-none"
        >
          <option value="general">General</option>
          <option value="finance">Finance</option>
          <option value="governance">Governance</option>
          <option value="security">Security</option>
          <option value="maintenance">Maintenance</option>
        </select>
        <textarea
          value={content}
          onChange={e => setContent(e.target.value)}
          placeholder="Paste bylaws, policies, AGM minutes, or estate documentation..."
          rows={4}
          className="w-full rounded-lg px-3 py-2 text-sm bg-black/20 text-white border border-white/10 outline-none resize-none"
        />
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs text-white/40">
            Uploaded documents are embedded into the RAG knowledge base.
          </p>
          <Button
            size="sm"
            onClick={submit}
            disabled={uploading || !title.trim() || content.trim().length < 10}
          >
            {uploading ? <Loader2 size={14} className="animate-spin" /> : 'Upload'}
          </Button>
        </div>
        {message && <p className="text-xs text-green-400">{message}</p>}
      </CardContent>
    </Card>
  );
}

function AgentsTab() {
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [runningId, setRunningId] = useState<string | null>(null);
  const [results, setResults] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { aiApi } = await import('@/lib/api/ai');
      const [status, docs] = await Promise.all([
        aiApi.getAgentsStatus(),
        aiApi.listKnowledgeDocuments(),
      ]);
      setAgents(status.agents);
      setDocuments(docs.documents);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load agents');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const runAgent = async (agentId: string) => {
    setRunningId(agentId);
    try {
      const { aiApi } = await import('@/lib/api/ai');
      let payload: Record<string, unknown>;
      if (agentId === 'accounting') {
        const review = await aiApi.reviewAccountingBooks();
        payload = review.review;
      } else if (agentId === 'finance') {
        const response = await aiApi.runAgent(agentId, { months: 6 });
        payload = response.result;
      } else {
        const response = await aiApi.runAgent(agentId);
        payload = response.result;
      }
      setResults(prev => ({
        ...prev,
        [agentId]: JSON.stringify(payload, null, 2),
      }));
    } catch (err) {
      setResults(prev => ({
        ...prev,
        [agentId]: err instanceof Error ? err.message : 'Run failed',
      }));
    } finally {
      setRunningId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-16 text-white/50 gap-2">
        <Loader2 size={18} className="animate-spin" /> Loading agents...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {error && <p className="text-sm text-red-400">{error}</p>}

      <motion.div
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
        initial="hidden"
        animate="visible"
        variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.07 } } }}
      >
        {agents.map(agent => {
          const Icon = AGENT_ICONS[agent.id] ?? Cpu;
          const hasResult = Boolean(results[agent.id]);
          return (
            <motion.div
              key={agent.id}
              variants={{
                hidden: { opacity: 0, y: 14 },
                visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
              }}
            >
              <Card
                className="border-0 shadow-sm card-hover"
                style={{ backgroundColor: '#10291D' }}
              >
                <CardContent className="p-5 space-y-4">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div
                        className="w-10 h-10 rounded-xl flex items-center justify-center"
                        style={{ backgroundColor: `${agent.color}20` }}
                      >
                        <Icon size={18} style={{ color: agent.color }} />
                      </div>
                      <div>
                        <p className="font-semibold text-white text-sm">{agent.name}</p>
                        <p className="text-xs text-white/40 mt-0.5">{agent.description}</p>
                      </div>
                    </div>
                    <span
                      className="text-xs px-2 py-0.5 rounded-full font-semibold capitalize"
                      style={{ backgroundColor: 'rgba(69,209,90,0.15)', color: '#45D15A' }}
                    >
                      {runningId === agent.id ? 'running' : hasResult ? 'ready' : 'active'}
                    </span>
                  </div>

                  {hasResult && (
                    <pre className="text-[11px] text-white/60 bg-black/20 rounded-lg p-3 overflow-auto max-h-32 whitespace-pre-wrap">
                      {results[agent.id]}
                    </pre>
                  )}

                  <div className="flex items-center justify-between pt-1">
                    <span className="text-xs text-white/40 capitalize">{agent.category}</span>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-xs text-white/50 hover:text-white gap-1 h-7 px-2"
                      disabled={runningId === agent.id}
                      onClick={() => void runAgent(agent.id)}
                    >
                      {runningId === agent.id ? (
                        <Loader2 size={12} className="animate-spin" />
                      ) : null}
                      Run Agent <ChevronRight size={12} />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          );
        })}
      </motion.div>

      <Card className="border-0" style={{ backgroundColor: '#10291D' }}>
        <CardContent className="p-5 space-y-4">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-white font-semibold text-sm">
              <BookOpen size={16} /> Knowledge Base ({documents.length})
            </div>
            <Button
              size="sm"
              variant="ghost"
              className="text-xs text-white/50"
              onClick={() => void load()}
            >
              Refresh
            </Button>
          </div>
          <KnowledgeUploadForm onUploaded={() => void load()} />
          <div className="space-y-2 max-h-64 overflow-auto">
            {documents.length === 0 ? (
              <p className="text-xs text-white/40">
                No uploaded documents yet. Add bylaws, policies, or minutes above.
              </p>
            ) : (
              documents.map(doc => (
                <div key={doc.doc_id} className="rounded-lg p-3 bg-black/20 border border-white/5">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm text-white font-medium">{doc.title}</p>
                    <span className="text-[10px] uppercase text-white/40">{doc.category}</span>
                  </div>
                  <p className="text-xs text-white/50 mt-1 line-clamp-2">{doc.preview}</p>
                  <p className="text-[10px] text-white/30 mt-2">
                    {doc.chunks} chunk(s) · {doc.source}
                  </p>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function InsightsTab() {
  const [insights, setInsights] = useState<InsightItem[]>([]);
  const [kpis, setKpis] = useState({
    ai_score: 0,
    risk_level: '—',
    insight_count: 0,
    automation_tasks: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      setLoading(true);
      setError(null);
      try {
        const { aiApi } = await import('@/lib/api/ai');
        const data = await aiApi.getInsights();
        setInsights(data.insights);
        setKpis(data.kpis);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load insights');
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-16 text-white/50 gap-2">
        <Loader2 size={18} className="animate-spin" /> Loading insights...
      </div>
    );
  }

  return (
    <motion.div
      className="space-y-4"
      initial="hidden"
      animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
    >
      {error && <p className="text-sm text-red-400">{error}</p>}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'AI Score', value: `${kpis.ai_score}/100`, icon: Brain, color: '#45D15A' },
          { label: 'Risk Level', value: kpis.risk_level, icon: AlertCircle, color: '#F9B233' },
          {
            label: 'Insights',
            value: `${kpis.insight_count} live`,
            icon: Sparkles,
            color: '#2DB7FF',
          },
          {
            label: 'Automation',
            value: `${kpis.automation_tasks} agents`,
            icon: Zap,
            color: '#6CFF74',
          },
        ].map(kpi => (
          <motion.div
            key={kpi.label}
            variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          >
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-4 flex items-center gap-3">
                <div
                  className="w-9 h-9 rounded-xl flex items-center justify-center"
                  style={{ backgroundColor: `${kpi.color}20` }}
                >
                  <kpi.icon size={16} style={{ color: kpi.color }} />
                </div>
                <div>
                  <p className="text-lg font-bold text-white">{kpi.value}</p>
                  <p className="text-xs text-white/40">{kpi.label}</p>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      {insights.length === 0 ? (
        <Card className="border-0" style={{ backgroundColor: '#10291D' }}>
          <CardContent className="p-6 text-sm text-white/50">
            No insights generated yet. Run agents from the AI Agents tab to populate this feed.
          </CardContent>
        </Card>
      ) : (
        insights.map(ins => (
          <motion.div
            key={ins.id}
            variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
          >
            <Card
              className="border-0 shadow-sm"
              style={{
                backgroundColor: '#10291D',
                borderLeft: `3px solid ${INSIGHT_COLORS[ins.type] || '#2DB7FF'}`,
              }}
            >
              <CardContent className="p-4 flex items-start justify-between gap-4">
                <div className="flex items-start gap-3">
                  <div
                    className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5"
                    style={{ backgroundColor: `${INSIGHT_COLORS[ins.type] || '#2DB7FF'}20` }}
                  >
                    <Sparkles size={14} style={{ color: INSIGHT_COLORS[ins.type] || '#2DB7FF' }} />
                  </div>
                  <div>
                    <p className="font-semibold text-white text-sm">{ins.title}</p>
                    <p className="text-xs text-white/50 mt-1">{ins.description}</p>
                    <p className="text-[10px] text-white/30 mt-2 uppercase">{ins.category}</p>
                  </div>
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  className="text-xs flex-shrink-0 text-white/50 hover:text-white"
                >
                  {ins.action}
                </Button>
              </CardContent>
            </Card>
          </motion.div>
        ))
      )}
    </motion.div>
  );
}

export default function AICenterPage() {
  const [activeTab, setActiveTab] = useState<Tab>('EstateGPT');
  const [agentCount, setAgentCount] = useState(6);

  useEffect(() => {
    void (async () => {
      try {
        const { aiApi } = await import('@/lib/api/ai');
        const status = await aiApi.getAgentsStatus();
        setAgentCount(status.active_count);
      } catch {
        // keep default badge count
      }
    })();
  }, []);

  return (
    <AppLayout activeRoute="/ai-center">
      <PageTransition>
        <div className="space-y-6">
          {/* Header */}
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }}
              >
                <Brain size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">AI Control Center</h1>
                <p className="text-sm text-white/50">EstateGPT · AI Agents · Predictive Insights</p>
              </div>
            </div>
            <div
              className="flex items-center gap-2 px-3 py-1.5 rounded-full"
              style={{
                backgroundColor: 'rgba(69,209,90,0.1)',
                border: '1px solid rgba(69,209,90,0.2)',
              }}
            >
              <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
              <span className="text-xs text-green-400 font-semibold">
                {agentCount} Agents Available
              </span>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex gap-1 p-1 rounded-xl" style={{ backgroundColor: '#10291D' }}>
            {TABS.map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className="flex-1 py-2 px-3 rounded-lg text-sm font-medium transition-all duration-200 flex items-center justify-center gap-2"
                style={
                  activeTab === tab
                    ? { backgroundColor: '#45D15A', color: '#07140D' }
                    : { color: 'rgba(255,255,255,0.5)' }
                }
              >
                {tab === 'EstateGPT' && <Bot size={14} />}
                {tab === 'AI Agents' && <Cpu size={14} />}
                {tab === 'Insights' && <Sparkles size={14} />}
                {tab}
              </button>
            ))}
          </div>

          {/* Tab Content */}
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              {activeTab === 'EstateGPT' && <EstateGPTTab />}
              {activeTab === 'AI Agents' && <AgentsTab />}
              {activeTab === 'Insights' && <InsightsTab />}
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
