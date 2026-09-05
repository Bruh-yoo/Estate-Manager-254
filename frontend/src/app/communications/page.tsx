'use client';
import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Mail,
  MessageSquare,
  Send,
  Plus,
  Search,
  CheckCheck,
  Sparkles,
  Eye,
  Inbox,
  Bot,
} from 'lucide-react';
import { communicationsApi, type CommunicationsMessage } from '@/lib/api/communications';
import { membersApi } from '@/lib/api/members';
import { toast } from 'sonner';

const TABS = ['AI Email', 'SMS', 'WhatsApp', 'Notifications'] as const;
type Tab = (typeof TABS)[number];

const containerVariants = { hidden: {}, visible: { transition: { staggerChildren: 0.07 } } };
const itemVariants = {
  hidden: { opacity: 0, y: 12 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { bg: string; color: string }> = {
    sent: { bg: 'rgba(69,209,90,0.15)', color: '#45D15A' },
    draft: { bg: 'rgba(201,206,214,0.1)', color: '#C9CED6' },
    scheduled: { bg: 'rgba(45,183,255,0.15)', color: '#2DB7FF' },
    failed: { bg: 'rgba(255,82,82,0.15)', color: '#FF5252' },
  };
  const s = map[status] ?? { bg: 'rgba(201,206,214,0.1)', color: '#C9CED6' };
  return (
    <span
      className="text-xs px-2 py-0.5 rounded-full font-semibold capitalize"
      style={{ backgroundColor: s.bg, color: s.color }}
    >
      {status}
    </span>
  );
}

function ComposeModal({
  onClose,
  type,
  members,
  onSent,
}: {
  onClose: () => void;
  type: string;
  members: Array<{ id: string; label: string }>;
  onSent: () => void;
}) {
  const [aiGenerating, setAiGenerating] = useState(false);
  const [aiContent, setAiContent] = useState('');
  const [recipientId, setRecipientId] = useState('');
  const [subject, setSubject] = useState('');
  const [sending, setSending] = useState(false);

  const generateAI = () => {
    setAiGenerating(true);
    setTimeout(() => {
      setAiContent(
        'Dear Resident,\n\nThis is a reminder that your service charge is due. Please pay via M-Pesa or bank transfer.\n\nBest regards,\nEstate Manager Administration'
      );
      setAiGenerating(false);
    }, 1500);
  };

  const handleSend = async () => {
    if (!recipientId || !aiContent.trim()) {
      toast.error('Select a recipient and enter a message');
      return;
    }
    setSending(true);
    try {
      await communicationsApi.send({
        recipient_id: recipientId,
        message_type: 'notification',
        channel: type === 'Email' ? 'email' : type === 'SMS' ? 'sms' : 'whatsapp',
        subject: type === 'Email' ? subject : undefined,
        content: aiContent,
      });
      toast.success(`${type} queued for delivery`);
      onSent();
      onClose();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to send message');
    } finally {
      setSending(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'rgba(0,0,0,0.7)' }}
    >
      <motion.div
        initial={{ scale: 0.95, y: 20 }}
        animate={{ scale: 1, y: 0 }}
        exit={{ scale: 0.95, y: 20 }}
        className="w-full max-w-2xl rounded-2xl shadow-2xl overflow-hidden"
        style={{ backgroundColor: '#0B1F16' }}
      >
        <div
          className="flex items-center justify-between p-5"
          style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}
        >
          <h3 className="font-bold text-white">Compose {type}</h3>
          <button onClick={onClose} className="text-white/40 hover:text-white transition-colors">
            ✕
          </button>
        </div>
        <div className="p-5 space-y-4">
          <div className="space-y-3">
            <div>
              <label className="text-xs text-white/50 mb-1 block">To</label>
              <select
                value={recipientId}
                onChange={e => setRecipientId(e.target.value)}
                className="w-full px-3 py-2.5 rounded-lg text-sm text-white outline-none"
                style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }}
              >
                <option value="">Select recipient…</option>
                {members.map(member => (
                  <option key={member.id} value={member.id}>
                    {member.label}
                  </option>
                ))}
              </select>
            </div>
            {type === 'Email' && (
              <div>
                <label className="text-xs text-white/50 mb-1 block">Subject</label>
                <input
                  value={subject}
                  onChange={e => setSubject(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg text-sm text-white outline-none"
                  placeholder="Email subject..."
                  style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }}
                />
              </div>
            )}
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs text-white/50">Message</label>
                <button
                  onClick={generateAI}
                  disabled={aiGenerating}
                  className="flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-lg transition-all disabled:opacity-50"
                  style={{ backgroundColor: 'rgba(69,209,90,0.15)', color: '#45D15A' }}
                >
                  <Sparkles size={12} />
                  {aiGenerating ? 'Generating...' : 'AI Generate'}
                </button>
              </div>
              <textarea
                rows={6}
                value={aiContent}
                onChange={e => setAiContent(e.target.value)}
                placeholder="Type your message or use AI to generate..."
                className="w-full px-3 py-2.5 rounded-lg text-sm text-white outline-none resize-none"
                style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }}
              />
            </div>
          </div>
          <div className="flex gap-3 justify-end">
            <Button variant="ghost" onClick={onClose} className="text-white/60 hover:text-white">
              Cancel
            </Button>
            <Button
              className="gap-2"
              disabled={sending}
              onClick={handleSend}
              style={{ backgroundColor: '#45D15A', color: '#07140D' }}
            >
              <Send size={14} /> {sending ? 'Sending…' : 'Send Now'}
            </Button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}

function EmailTab({
  messages,
  members,
  onSent,
}: {
  messages: CommunicationsMessage[];
  members: Array<{ id: string; label: string }>;
  onSent: () => void;
}) {
  const [showCompose, setShowCompose] = useState(false);
  const sentCount = messages.filter(m => m.status === 'sent').length;
  return (
    <>
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="space-y-4"
      >
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            { label: 'Sent This Month', value: String(sentCount), icon: Send, color: '#45D15A' },
            {
              label: 'Total Messages',
              value: String(messages.length),
              icon: Eye,
              color: '#2DB7FF',
            },
            {
              label: 'Queued',
              value: String(messages.filter(m => m.status === 'queued').length),
              icon: Inbox,
              color: '#F9B233',
            },
            {
              label: 'Failed',
              value: String(messages.filter(m => m.status === 'failed').length),
              icon: Bot,
              color: '#6CFF74',
            },
          ].map(kpi => (
            <motion.div key={kpi.label} variants={itemVariants}>
              <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
                <CardContent className="p-4 flex items-center gap-3">
                  <div
                    className="w-9 h-9 rounded-xl flex items-center justify-center"
                    style={{ backgroundColor: `${kpi.color}20` }}
                  >
                    <kpi.icon size={16} style={{ color: kpi.color }} />
                  </div>
                  <div>
                    <p className="text-xl font-bold text-white">{kpi.value}</p>
                    <p className="text-xs text-white/40">{kpi.label}</p>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
        <div className="flex items-center justify-between">
          <div
            className="flex items-center gap-2 px-3 py-2 rounded-lg flex-1 max-w-xs"
            style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.08)' }}
          >
            <Search size={14} className="text-white/30" />
            <input
              placeholder="Search emails..."
              className="bg-transparent text-sm text-white placeholder-white/30 outline-none flex-1"
            />
          </div>
          <Button
            size="sm"
            className="gap-2"
            onClick={() => setShowCompose(true)}
            style={{ backgroundColor: '#45D15A', color: '#07140D' }}
          >
            <Plus size={14} /> Compose
          </Button>
        </div>
        <Card className="border-0 shadow-sm overflow-hidden" style={{ backgroundColor: '#10291D' }}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                  {['To', 'Subject', 'Type', 'Date', 'Opens', 'Status', ''].map(h => (
                    <th
                      key={h}
                      className="px-4 py-3 text-left text-xs font-semibold text-white/40 uppercase tracking-wider"
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {messages.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-white/40 text-sm">
                      No email messages yet
                    </td>
                  </tr>
                ) : (
                  messages.map((email, i) => (
                    <motion.tr
                      key={email.id}
                      variants={itemVariants}
                      className="transition-colors hover:bg-white/5"
                      style={{
                        borderBottom:
                          i < messages.length - 1 ? '1px solid rgba(255,255,255,0.05)' : 'none',
                      }}
                    >
                      <td className="px-4 py-3 text-white/80 text-xs">
                        {email.recipient_id.slice(0, 8)}…
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <span className="text-white/80 text-xs truncate max-w-[200px]">
                            {email.subject ?? '(no subject)'}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className="text-xs px-2 py-0.5 rounded-full capitalize"
                          style={{ backgroundColor: 'rgba(45,183,255,0.1)', color: '#2DB7FF' }}
                        >
                          {email.message_type}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-white/40 text-xs">
                        {new Date(email.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3 text-white/60 text-xs font-mono">—</td>
                      <td className="px-4 py-3">
                        <StatusBadge status={email.status} />
                      </td>
                      <td className="px-4 py-3">
                        <button className="text-white/30 hover:text-white transition-colors">
                          <Eye size={14} />
                        </button>
                      </td>
                    </motion.tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </motion.div>
      <AnimatePresence>
        {showCompose && (
          <ComposeModal
            onClose={() => setShowCompose(false)}
            type="Email"
            members={members}
            onSent={onSent}
          />
        )}
      </AnimatePresence>
    </>
  );
}

function SMSTab({
  messages,
  members,
  onSent,
}: {
  messages: CommunicationsMessage[];
  members: Array<{ id: string; label: string }>;
  onSent: () => void;
}) {
  const [showCompose, setShowCompose] = useState(false);
  return (
    <>
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="space-y-4"
      >
        <div className="flex items-center justify-between">
          <p className="text-sm text-white/50">{messages.length} SMS message(s)</p>
          <Button
            size="sm"
            className="gap-2"
            onClick={() => setShowCompose(true)}
            style={{ backgroundColor: '#45D15A', color: '#07140D' }}
          >
            <Plus size={14} /> New SMS
          </Button>
        </div>
        {messages.length === 0 ? (
          <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
            <CardContent className="p-5 text-sm text-white/50">No SMS messages yet</CardContent>
          </Card>
        ) : (
          messages.map(sms => (
            <motion.div key={sms.id} variants={itemVariants}>
              <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
                <CardContent className="p-5">
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div>
                      <p className="font-semibold text-white text-sm">
                        {sms.recipient_id.slice(0, 8)}…
                      </p>
                      <p className="text-xs text-white/40 mt-0.5">
                        {new Date(sms.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="text-right">
                      <StatusBadge status={sms.status} />
                    </div>
                  </div>
                  <p className="text-sm text-white/70 bg-white/5 rounded-lg p-3">{sms.content}</p>
                </CardContent>
              </Card>
            </motion.div>
          ))
        )}
      </motion.div>
      <AnimatePresence>
        {showCompose && (
          <ComposeModal
            onClose={() => setShowCompose(false)}
            type="SMS"
            members={members}
            onSent={onSent}
          />
        )}
      </AnimatePresence>
    </>
  );
}

function WhatsAppTab({ messages }: { messages: CommunicationsMessage[] }) {
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div className="flex items-center justify-between">
        <p className="text-sm text-white/50">{messages.length} WhatsApp message(s)</p>
        <Button size="sm" className="gap-2" style={{ backgroundColor: '#25D366', color: '#fff' }}>
          <MessageSquare size={14} /> New Message
        </Button>
      </div>
      {messages.length === 0 ? (
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardContent className="p-5 text-sm text-white/50">No WhatsApp messages yet</CardContent>
        </Card>
      ) : (
        messages.map(msg => (
          <motion.div key={msg.id} variants={itemVariants}>
            <Card
              className="border-0 shadow-sm card-hover cursor-pointer"
              style={{ backgroundColor: '#10291D' }}
            >
              <CardContent className="p-5">
                <div className="flex items-start gap-4">
                  <div
                    className="w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0"
                    style={{ backgroundColor: '#25D36620' }}
                  >
                    <MessageSquare size={18} style={{ color: '#25D366' }} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <p className="font-semibold text-white text-sm">
                        {msg.recipient_id.slice(0, 8)}…
                      </p>
                      <span className="text-xs text-white/30">
                        {new Date(msg.created_at).toLocaleString()}
                      </span>
                    </div>
                    <p className="text-sm text-white/70 mt-2 truncate">{msg.content}</p>
                    <div className="flex items-center gap-1 mt-2">
                      <CheckCheck size={14} style={{ color: '#25D366' }} />
                      <span className="text-xs text-white/40 capitalize">{msg.status}</span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))
      )}
    </motion.div>
  );
}

function NotificationsTab({ messages }: { messages: CommunicationsMessage[] }) {
  const typeColor: Record<string, string> = {
    sent: '#45D15A',
    queued: '#2DB7FF',
    failed: '#FF5252',
  };
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-3"
    >
      <div className="flex items-center justify-between">
        <p className="text-sm text-white/50">{messages.length} in-app notification(s)</p>
        <Button size="sm" variant="ghost" className="text-xs text-white/50 hover:text-white">
          Mark all read
        </Button>
      </div>
      {messages.length === 0 ? (
        <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
          <CardContent className="p-4 text-sm text-white/50">
            No in-app notifications yet
          </CardContent>
        </Card>
      ) : (
        messages.map(n => (
          <motion.div key={n.id} variants={itemVariants}>
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-4 flex items-start gap-3">
                <div
                  className="w-2 h-2 rounded-full mt-2 flex-shrink-0"
                  style={{ backgroundColor: typeColor[n.status] ?? '#2DB7FF' }}
                />
                <div className="flex-1">
                  <p className="font-semibold text-white text-sm">{n.subject ?? 'Notification'}</p>
                  <p className="text-xs text-white/50 mt-0.5">{n.content}</p>
                  <p className="text-xs text-white/30 mt-1">
                    {new Date(n.created_at).toLocaleString()}
                  </p>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))
      )}
    </motion.div>
  );
}

export default function CommunicationsPage() {
  const [activeTab, setActiveTab] = useState<Tab>('AI Email');
  const queryClient = useQueryClient();

  const { data: members = [] } = useQuery({
    queryKey: ['comms-members'],
    queryFn: () => membersApi.list({ limit: 200 }),
  });

  const memberOptions = members.map(m => ({
    id: m.id,
    label: `${m.first_name} ${m.last_name} (${m.member_number})`,
  }));

  const refreshMessages = () => {
    queryClient.invalidateQueries({ queryKey: ['comms-messages'] });
  };

  const channelForTab = (tab: Tab): string | undefined => {
    if (tab === 'AI Email') return 'email';
    if (tab === 'SMS') return 'sms';
    if (tab === 'WhatsApp') return 'whatsapp';
    if (tab === 'Notifications') return 'in_app';
    return undefined;
  };

  const { data: messageData = { items: [], total: 0 } } = useQuery({
    queryKey: ['comms-messages', activeTab],
    queryFn: () =>
      communicationsApi.listMessages({ channel: channelForTab(activeTab), limit: 100 }),
  });

  const messages = messageData.items;

  return (
    <AppLayout activeRoute="/communications">
      <PageTransition>
        <div className="space-y-6">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #2DB7FF, #0080CC)' }}
              >
                <Mail size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">Communications</h1>
                <p className="text-sm text-white/50">AI Email · SMS · WhatsApp · Notifications</p>
              </div>
            </div>
          </div>

          <div className="flex gap-1 p-1 rounded-xl" style={{ backgroundColor: '#10291D' }}>
            {TABS.map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className="flex-1 py-2 px-3 rounded-lg text-sm font-medium transition-all duration-200"
                style={
                  activeTab === tab
                    ? { backgroundColor: '#45D15A', color: '#07140D' }
                    : { color: 'rgba(255,255,255,0.5)' }
                }
              >
                {tab}
              </button>
            ))}
          </div>

          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              {activeTab === 'AI Email' && (
                <EmailTab messages={messages} members={memberOptions} onSent={refreshMessages} />
              )}
              {activeTab === 'SMS' && (
                <SMSTab messages={messages} members={memberOptions} onSent={refreshMessages} />
              )}
              {activeTab === 'WhatsApp' && <WhatsAppTab messages={messages} />}
              {activeTab === 'Notifications' && <NotificationsTab messages={messages} />}
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
