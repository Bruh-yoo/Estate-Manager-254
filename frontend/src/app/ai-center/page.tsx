'use client';
import React, { useState, useRef, useEffect } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Bot, Cpu, Send, Paperclip, Mic, TrendingUp, Shield, Wrench, DollarSign, CheckCircle, AlertCircle, Zap, Brain, FileSpreadsheet, ChevronRight, Sparkles, Database } from 'lucide-react';

const TABS = ['EstateGPT', 'AI Agents', 'Insights'] as const;
type Tab = typeof TABS[number];

const AI_AGENTS = [
  { id: 1, name: 'Finance Agent', desc: 'Collections, arrears, forecasting', icon: DollarSign, color: '#45D15A', status: 'active', cpu: 12, mem: 34, tasks: 8, confidence: 94 },
  { id: 2, name: 'Security Agent', desc: 'Threat detection, incident analysis', icon: Shield, color: '#FF5252', status: 'active', cpu: 28, mem: 52, tasks: 3, confidence: 89 },
  { id: 3, name: 'Maintenance Agent', desc: 'Predictive maintenance, scheduling', icon: Wrench, color: '#F9B233', status: 'active', cpu: 8, mem: 28, tasks: 12, confidence: 91 },
  { id: 4, name: 'Compliance Agent', desc: 'Audit trails, regulatory checks', icon: CheckCircle, color: '#2DB7FF', status: 'idle', cpu: 2, mem: 18, tasks: 1, confidence: 97 },
  { id: 5, name: 'Collections Agent', desc: 'Automated reminders, payment tracking', icon: TrendingUp, color: '#6CFF74', status: 'active', cpu: 15, mem: 40, tasks: 24, confidence: 88 },
  { id: 6, name: 'Data Quality Agent', desc: 'Deduplication, validation, enrichment', icon: Database, color: '#C9CED6', status: 'processing', cpu: 45, mem: 68, tasks: 6, confidence: 96 },
];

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

const MOCK_RESPONSES: Record<string, string> = {
  default: `Based on the current estate data, here is a summary:\n\n**Key Metrics (July 2026)**\n- Total Members: 247 active\n- Collection Rate: 84.3% (KES 8.2M of KES 9.7M due)\n- Outstanding Arrears: KES 1.5M across 38 units\n- Maintenance Jobs: 12 open, 3 critical\n\nWould you like me to drill down into any specific area?`,
  arrears: `**Top 10 Members with Outstanding Arrears**\n\n1. Unit B101 — Amina Hassan — KES 126,000 (3 months)\n2. Unit C201 — Samuel Otieno — KES 91,500 (3 months)\n3. Unit A201 — Peter Mwangi — KES 68,000 (2 months)\n4. Unit D201 — James Njoroge — KES 55,000 (2 months)\n5. Unit A102 — Grace Wanjiku — KES 27,500 (1 month)\n\n*Recommendation: Send automated reminders to all 5 members. Escalate B101 and C201 to board review.*`,
  report: `**Monthly Collection Report — July 2026**\n\n📊 Total Billed: KES 9,745,000\n✅ Collected: KES 8,214,000 (84.3%)\n⚠️ Outstanding: KES 1,531,000\n\n**By Payment Method:**\n- M-Pesa: 68% (KES 5.6M)\n- Bank Transfer: 24% (KES 2.0M)\n- Cash: 8% (KES 0.6M)\n\n*Collection rate improved by 3.2% vs June 2026.*`,
};

function TypingDots() {
  return (
    <div className="flex items-center gap-1 px-1">
      {[0, 1, 2].map((i) => (
        <motion.div key={i} className="w-2 h-2 rounded-full" style={{ backgroundColor: '#45D15A' }}
          animate={{ scale: [1, 1.4, 1], opacity: [0.5, 1, 0.5] }}
          transition={{ duration: 0.8, repeat: Infinity, delay: i * 0.2 }} />
      ))}
    </div>
  );
}

function EstateGPTTab() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: '0',
      role: 'assistant',
      content: "Hello! I'm **EstateGPT**, your AI assistant for Estate Manager. I can help you with member data, financial reports, maintenance schedules, security insights, and much more.\n\nWhat would you like to know today?",
      timestamp: new Date(),
    }
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = (text: string) => {
    if (!text.trim() || isTyping) return;
    const userMsg: ChatMessage = { id: Date.now().toString(), role: 'user', content: text, timestamp: new Date() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsTyping(true);

    const typingMsg: ChatMessage = { id: 'typing', role: 'assistant', content: '', timestamp: new Date(), typing: true };
    setMessages(prev => [...prev, typingMsg]);

    const lower = text.toLowerCase();
    const response = lower.includes('arrear') ? MOCK_RESPONSES.arrears
      : lower.includes('report') || lower.includes('collection') ? MOCK_RESPONSES.report
      : MOCK_RESPONSES.default;

    setTimeout(() => {
      setIsTyping(false);
      setMessages(prev => prev.filter(m => m.id !== 'typing').concat({
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response,
        timestamp: new Date(),
      }));
    }, 1800);
  };

  const renderContent = (content: string) => {
    return content.split('\n').map((line, i) => {
      if (line.startsWith('**') && line.endsWith('**')) {
        return <p key={i} className="font-bold text-white mt-2 mb-1">{line.replace(/\*\*/g, '')}</p>;
      }
      if (line.startsWith('- ') || line.startsWith('* ')) {
        return <p key={i} className="text-white/80 text-sm ml-2">• {line.slice(2)}</p>;
      }
      if (/^\d+\./.test(line)) {
        return <p key={i} className="text-white/80 text-sm">{line}</p>;
      }
      if (line.includes('**')) {
        const parts = line.split('**');
        return <p key={i} className="text-white/80 text-sm">{parts.map((p, j) => j % 2 === 1 ? <strong key={j} className="text-white">{p}</strong> : p)}</p>;
      }
      if (line.startsWith('📊') || line.startsWith('✅') || line.startsWith('⚠️') || line.startsWith('*')) {
        return <p key={i} className="text-white/70 text-sm italic">{line}</p>;
      }
      return line ? <p key={i} className="text-white/80 text-sm">{line}</p> : <div key={i} className="h-1" />;
    });
  };

  return (
    <div className="flex flex-col h-[calc(100vh-220px)] min-h-[500px]">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto scrollbar-thin space-y-4 pr-1 pb-4">
        {messages.map((msg) => (
          <motion.div key={msg.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }}
            className={`flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${msg.role === 'assistant' ? '' : 'bg-white/10'}`}
              style={msg.role === 'assistant' ? { background: 'linear-gradient(135deg, #45D15A, #2FA84F)' } : {}}>
              {msg.role === 'assistant' ? <Bot size={16} className="text-white" /> : <span className="text-xs font-bold text-white">U</span>}
            </div>
            <div className={`max-w-[75%] rounded-2xl px-4 py-3 ${msg.role === 'user' ? 'rounded-tr-sm' : 'rounded-tl-sm'}`}
              style={{ backgroundColor: msg.role === 'user' ? 'rgba(69,209,90,0.2)' : '#10291D', border: '1px solid rgba(255,255,255,0.06)' }}>
              {msg.typing ? <TypingDots /> : (
                <div className="space-y-0.5">{renderContent(msg.content)}</div>
              )}
              {!msg.typing && (
                <p className="text-xs text-white/25 mt-2">
                  {msg.timestamp.toLocaleTimeString('en-KE', { hour: '2-digit', minute: '2-digit' })}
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
          {SUGGESTED_PROMPTS.slice(0, 4).map((p) => (
            <button key={p} onClick={() => sendMessage(p)}
              className="text-xs px-3 py-1.5 rounded-full border transition-all hover:border-green-400/50"
              style={{ backgroundColor: 'rgba(69,209,90,0.08)', borderColor: 'rgba(69,209,90,0.2)', color: 'rgba(255,255,255,0.7)' }}>
              {p}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="flex items-end gap-2 pt-3" style={{ borderTop: '1px solid rgba(255,255,255,0.08)' }}>
        <div className="flex-1 flex items-end gap-2 rounded-xl px-4 py-3" style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(input); } }}
            placeholder="Ask EstateGPT anything about your estate..."
            rows={1}
            className="flex-1 bg-transparent text-sm text-white placeholder-white/30 resize-none outline-none"
            style={{ maxHeight: '120px' }}
          />
          <div className="flex items-center gap-1 flex-shrink-0">
            <button className="p-1.5 rounded-lg text-white/30 hover:text-white/60 transition-colors">
              <Paperclip size={16} />
            </button>
            <button className="p-1.5 rounded-lg text-white/30 hover:text-white/60 transition-colors">
              <FileSpreadsheet size={16} />
            </button>
            <button className="p-1.5 rounded-lg text-white/30 hover:text-white/60 transition-colors">
              <Mic size={16} />
            </button>
          </div>
        </div>
        <motion.button whileTap={{ scale: 0.9 }} onClick={() => sendMessage(input)} disabled={!input.trim() || isTyping}
          className="w-11 h-11 rounded-xl flex items-center justify-center transition-all disabled:opacity-40"
          style={{ background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }}>
          <Send size={16} className="text-white" />
        </motion.button>
      </div>
    </div>
  );
}

function AgentsTab() {
  return (
    <motion.div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
      initial="hidden" animate="visible" variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.07 } } }}>
      {AI_AGENTS.map((agent) => (
        <motion.div key={agent.id} variants={{ hidden: { opacity: 0, y: 14 }, visible: { opacity: 1, y: 0, transition: { duration: 0.3 } } }}>
          <Card className="border-0 shadow-sm card-hover" style={{ backgroundColor: '#10291D' }}>
            <CardContent className="p-5 space-y-4">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ backgroundColor: `${agent.color}20` }}>
                    <agent.icon size={18} style={{ color: agent.color }} />
                  </div>
                  <div>
                    <p className="font-semibold text-white text-sm">{agent.name}</p>
                    <p className="text-xs text-white/40 mt-0.5">{agent.desc}</p>
                  </div>
                </div>
                <span className="text-xs px-2 py-0.5 rounded-full font-semibold capitalize"
                  style={{
                    backgroundColor: agent.status === 'active' ? 'rgba(69,209,90,0.15)' : agent.status === 'processing' ? 'rgba(45,183,255,0.15)' : 'rgba(201,206,214,0.1)',
                    color: agent.status === 'active' ? '#45D15A' : agent.status === 'processing' ? '#2DB7FF' : '#C9CED6'
                  }}>
                  {agent.status}
                </span>
              </div>
              <div className="space-y-2">
                {[
                  { label: 'CPU', value: agent.cpu, color: agent.cpu > 40 ? '#F9B233' : '#45D15A' },
                  { label: 'Memory', value: agent.mem, color: agent.mem > 60 ? '#F9B233' : '#2DB7FF' },
                  { label: 'Confidence', value: agent.confidence, color: '#6CFF74' },
                ].map((m) => (
                  <div key={m.label}>
                    <div className="flex justify-between text-xs text-white/40 mb-1">
                      <span>{m.label}</span>
                      <span className="font-semibold" style={{ color: m.color }}>{m.value}%</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-white/10">
                      <motion.div className="h-full rounded-full" style={{ backgroundColor: m.color }}
                        initial={{ width: 0 }} animate={{ width: `${m.value}%` }} transition={{ duration: 0.8, delay: 0.2 }} />
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex items-center justify-between pt-1">
                <span className="text-xs text-white/40">{agent.tasks} active tasks</span>
                <Button size="sm" variant="ghost" className="text-xs text-white/50 hover:text-white gap-1 h-7 px-2">
                  View Logs <ChevronRight size={12} />
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </motion.div>
  );
}

function InsightsTab() {
  const insights = [
    { id: 1, type: 'warning', title: 'Arrears Spike Detected', desc: '8 units have not paid for 2+ months. Recommend escalation.', action: 'View Arrears', color: '#F9B233' },
    { id: 2, type: 'info', title: 'Maintenance Prediction', desc: 'Pump in Block C likely to fail within 30 days based on usage patterns.', action: 'Schedule Service', color: '#2DB7FF' },
    { id: 3, type: 'success', title: 'Collection Improvement', desc: 'July collections up 3.2% vs June. Automated reminders are working.', action: 'View Report', color: '#45D15A' },
    { id: 4, type: 'danger', title: 'Security Anomaly', desc: 'Unusual vehicle activity at Gate A between 02:00–04:00 AM this week.', action: 'Review Footage', color: '#FF5252' },
    { id: 5, type: 'info', title: 'Budget Forecast', desc: 'At current spend rate, Q3 maintenance budget will be exhausted by August 20.', action: 'Review Budget', color: '#2DB7FF' },
  ];
  return (
    <motion.div className="space-y-4" initial="hidden" animate="visible" variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'AI Score', value: '87/100', icon: Brain, color: '#45D15A' },
          { label: 'Risk Level', value: 'Medium', icon: AlertCircle, color: '#F9B233' },
          { label: 'Insights', value: '5 new', icon: Sparkles, color: '#2DB7FF' },
          { label: 'Automation', value: '24 tasks', icon: Zap, color: '#6CFF74' },
        ].map((kpi) => (
          <motion.div key={kpi.label} variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-4 flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ backgroundColor: `${kpi.color}20` }}>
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
      {insights.map((ins) => (
        <motion.div key={ins.id} variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}>
          <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D', borderLeft: `3px solid ${ins.color}` }}>
            <CardContent className="p-4 flex items-start justify-between gap-4">
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5" style={{ backgroundColor: `${ins.color}20` }}>
                  <Sparkles size={14} style={{ color: ins.color }} />
                </div>
                <div>
                  <p className="font-semibold text-white text-sm">{ins.title}</p>
                  <p className="text-xs text-white/50 mt-1">{ins.desc}</p>
                </div>
              </div>
              <Button size="sm" variant="ghost" className="text-xs flex-shrink-0 text-white/50 hover:text-white">{ins.action}</Button>
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </motion.div>
  );
}

export default function AICenterPage() {
  const [activeTab, setActiveTab] = useState<Tab>('EstateGPT');

  return (
    <AppLayout activeRoute="/ai-center">
      <PageTransition>
        <div className="space-y-6">
          {/* Header */}
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }}>
                <Brain size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">AI Control Center</h1>
                <p className="text-sm text-white/50">EstateGPT · AI Agents · Predictive Insights</p>
              </div>
            </div>
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full" style={{ backgroundColor: 'rgba(69,209,90,0.1)', border: '1px solid rgba(69,209,90,0.2)' }}>
              <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
              <span className="text-xs text-green-400 font-semibold">6 Agents Running</span>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex gap-1 p-1 rounded-xl" style={{ backgroundColor: '#10291D' }}>
            {TABS.map((tab) => (
              <button key={tab} onClick={() => setActiveTab(tab)}
                className="flex-1 py-2 px-3 rounded-lg text-sm font-medium transition-all duration-200 flex items-center justify-center gap-2"
                style={activeTab === tab ? { backgroundColor: '#45D15A', color: '#07140D' } : { color: 'rgba(255,255,255,0.5)' }}>
                {tab === 'EstateGPT' && <Bot size={14} />}
                {tab === 'AI Agents' && <Cpu size={14} />}
                {tab === 'Insights' && <Sparkles size={14} />}
                {tab}
              </button>
            ))}
          </div>

          {/* Tab Content */}
          <AnimatePresence mode="wait">
            <motion.div key={activeTab} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.2 }}>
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
