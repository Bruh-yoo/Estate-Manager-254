'use client';
import React, { useState } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Mail, MessageSquare, Send, Plus, Search, CheckCheck, Sparkles, Eye, Inbox, Bot } from 'lucide-react';

const TABS = ['AI Email', 'SMS', 'WhatsApp', 'Notifications'] as const;
type Tab = typeof TABS[number];

const EMAILS = [
  { id: 1, to: 'All Members', subject: 'July 2026 Service Charge Statement', status: 'sent', date: '2026-07-01', opens: 187, type: 'bulk', ai: true },
  { id: 2, to: 'Amina Hassan', subject: 'Arrears Notice — 3 Months Outstanding', status: 'sent', date: '2026-07-05', opens: 1, type: 'individual', ai: true },
  { id: 3, to: 'Block B Residents', subject: 'Water Interruption — July 20 (6AM–2PM)', status: 'sent', date: '2026-07-18', opens: 34, type: 'group', ai: false },
  { id: 4, to: 'All Members', subject: 'AGM Notice — August 15, 2026', status: 'draft', date: '2026-07-19', opens: 0, type: 'bulk', ai: true },
  { id: 5, to: 'Board Members', subject: 'Board Meeting Agenda — July 22', status: 'scheduled', date: '2026-07-20', opens: 0, type: 'group', ai: false },
];

const SMS_MESSAGES = [
  { id: 1, to: 'All Members (247)', message: 'Reminder: July service charge of KES 28,500 due by July 31. Pay via M-Pesa Paybill 123456.', status: 'sent', date: '2026-07-01', delivered: 241 },
  { id: 2, to: 'Arrears Members (38)', message: 'URGENT: Your account has outstanding arrears. Please contact the office immediately.', status: 'sent', date: '2026-07-10', delivered: 36 },
  { id: 3, to: 'Block A (62)', message: 'Maintenance scheduled for Block A lifts on July 21, 9AM–5PM. Use stairs.', status: 'sent', date: '2026-07-18', delivered: 60 },
];

const WHATSAPP_MSGS = [
  { id: 1, group: 'Estate Manager Official', message: 'Good morning residents! 🌅 July statements have been sent to your emails.', time: '08:00', date: 'Today', sender: 'Admin', read: 187 },
  { id: 2, group: 'Block A Residents', message: 'Reminder: Lift maintenance tomorrow 9AM–5PM. Please use stairs.', time: '17:30', date: 'Yesterday', sender: 'Admin', read: 62 },
  { id: 3, group: 'Board Members', message: 'Board meeting agenda attached. Please review before Tuesday.', time: '14:00', date: '2026-07-18', sender: 'Secretary', read: 6 },
];

const containerVariants = { hidden: {}, visible: { transition: { staggerChildren: 0.07 } } };
const itemVariants = { hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0, transition: { duration: 0.3 } } };

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { bg: string; color: string }> = {
    sent: { bg: 'rgba(69,209,90,0.15)', color: '#45D15A' },
    draft: { bg: 'rgba(201,206,214,0.1)', color: '#C9CED6' },
    scheduled: { bg: 'rgba(45,183,255,0.15)', color: '#2DB7FF' },
    failed: { bg: 'rgba(255,82,82,0.15)', color: '#FF5252' },
  };
  const s = map[status] ?? { bg: 'rgba(201,206,214,0.1)', color: '#C9CED6' };
  return (
    <span className="text-xs px-2 py-0.5 rounded-full font-semibold capitalize"
      style={{ backgroundColor: s.bg, color: s.color }}>{status}</span>
  );
}

function ComposeModal({ onClose, type }: { onClose: () => void; type: string }) {
  const [aiGenerating, setAiGenerating] = useState(false);
  const [aiContent, setAiContent] = useState('');

  const generateAI = () => {
    setAiGenerating(true);
    setTimeout(() => {
      setAiContent('Dear Resident,\n\nThis is a reminder that your July 2026 service charge of KES 28,500 is due by July 31, 2026.\n\nPayment Options:\n• M-Pesa Paybill: 123456, Account: Your Unit Number\n• Bank Transfer: Equity Bank, A/C 0123456789\n\nFor queries, contact us at admin@estatemanager.co.ke\n\nBest regards,\nEstate Manager Administration');
      setAiGenerating(false);
    }, 1500);
  };

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{ backgroundColor: 'rgba(0,0,0,0.7)' }}>
      <motion.div initial={{ scale: 0.95, y: 20 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.95, y: 20 }}
        className="w-full max-w-2xl rounded-2xl shadow-2xl overflow-hidden" style={{ backgroundColor: '#0B1F16' }}>
        <div className="flex items-center justify-between p-5" style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
          <h3 className="font-bold text-white">Compose {type}</h3>
          <button onClick={onClose} className="text-white/40 hover:text-white transition-colors">✕</button>
        </div>
        <div className="p-5 space-y-4">
          <div className="space-y-3">
            <div>
              <label className="text-xs text-white/50 mb-1 block">To</label>
              <select className="w-full px-3 py-2.5 rounded-lg text-sm text-white outline-none" style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }}>
                <option>All Members (247)</option>
                <option>Block A Residents (62)</option>
                <option>Block B Residents (58)</option>
                <option>Arrears Members (38)</option>
                <option>Board Members (6)</option>
              </select>
            </div>
            {type === 'Email' && (
              <div>
                <label className="text-xs text-white/50 mb-1 block">Subject</label>
                <input className="w-full px-3 py-2.5 rounded-lg text-sm text-white outline-none" placeholder="Email subject..."
                  style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }} />
              </div>
            )}
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs text-white/50">Message</label>
                <button onClick={generateAI} disabled={aiGenerating}
                  className="flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-lg transition-all disabled:opacity-50"
                  style={{ backgroundColor: 'rgba(69,209,90,0.15)', color: '#45D15A' }}>
                  <Sparkles size={12} />
                  {aiGenerating ? 'Generating...' : 'AI Generate'}
                </button>
              </div>
              <textarea rows={6} value={aiContent} onChange={(e) => setAiContent(e.target.value)}
                placeholder="Type your message or use AI to generate..."
                className="w-full px-3 py-2.5 rounded-lg text-sm text-white outline-none resize-none"
                style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.1)' }} />
            </div>
          </div>
          <div className="flex gap-3 justify-end">
            <Button variant="ghost" onClick={onClose} className="text-white/60 hover:text-white">Cancel</Button>
            <Button className="gap-2" style={{ backgroundColor: '#45D15A', color: '#07140D' }}>
              <Send size={14} /> Send Now
            </Button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}

function EmailTab() {
  const [showCompose, setShowCompose] = useState(false);
  return (
    <>
      <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-4">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            { label: 'Sent This Month', value: '12', icon: Send, color: '#45D15A' },
            { label: 'Total Opens', value: '1,847', icon: Eye, color: '#2DB7FF' },
            { label: 'Drafts', value: '3', icon: Inbox, color: '#F9B233' },
            { label: 'AI Generated', value: '8', icon: Bot, color: '#6CFF74' },
          ].map((kpi) => (
            <motion.div key={kpi.label} variants={itemVariants}>
              <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
                <CardContent className="p-4 flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ backgroundColor: `${kpi.color}20` }}>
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
          <div className="flex items-center gap-2 px-3 py-2 rounded-lg flex-1 max-w-xs" style={{ backgroundColor: '#10291D', border: '1px solid rgba(255,255,255,0.08)' }}>
            <Search size={14} className="text-white/30" />
            <input placeholder="Search emails..." className="bg-transparent text-sm text-white placeholder-white/30 outline-none flex-1" />
          </div>
          <Button size="sm" className="gap-2" onClick={() => setShowCompose(true)} style={{ backgroundColor: '#45D15A', color: '#07140D' }}>
            <Plus size={14} /> Compose
          </Button>
        </div>
        <Card className="border-0 shadow-sm overflow-hidden" style={{ backgroundColor: '#10291D' }}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                  {['To', 'Subject', 'Type', 'Date', 'Opens', 'Status', ''].map(h => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-white/40 uppercase tracking-wider">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {EMAILS.map((email, i) => (
                  <motion.tr key={email.id} variants={itemVariants}
                    className="transition-colors hover:bg-white/5"
                    style={{ borderBottom: i < EMAILS.length - 1 ? '1px solid rgba(255,255,255,0.05)' : 'none' }}>
                    <td className="px-4 py-3 text-white/80 text-xs">{email.to}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        {email.ai && <span className="text-xs px-1.5 py-0.5 rounded-full" style={{ backgroundColor: 'rgba(69,209,90,0.15)', color: '#45D15A' }}>AI</span>}
                        <span className="text-white/80 text-xs truncate max-w-[200px]">{email.subject}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs px-2 py-0.5 rounded-full capitalize" style={{ backgroundColor: 'rgba(45,183,255,0.1)', color: '#2DB7FF' }}>{email.type}</span>
                    </td>
                    <td className="px-4 py-3 text-white/40 text-xs">{email.date}</td>
                    <td className="px-4 py-3 text-white/60 text-xs font-mono">{email.opens}</td>
                    <td className="px-4 py-3"><StatusBadge status={email.status} /></td>
                    <td className="px-4 py-3">
                      <button className="text-white/30 hover:text-white transition-colors"><Eye size={14} /></button>
                    </td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </motion.div>
      <AnimatePresence>
        {showCompose && <ComposeModal onClose={() => setShowCompose(false)} type="Email" />}
      </AnimatePresence>
    </>
  );
}

function SMSTab() {
  const [showCompose, setShowCompose] = useState(false);
  return (
    <>
      <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-4">
        <div className="flex items-center justify-between">
          <p className="text-sm text-white/50">{SMS_MESSAGES.length} campaigns sent this month</p>
          <Button size="sm" className="gap-2" onClick={() => setShowCompose(true)} style={{ backgroundColor: '#45D15A', color: '#07140D' }}>
            <Plus size={14} /> New SMS
          </Button>
        </div>
        {SMS_MESSAGES.map((sms) => (
          <motion.div key={sms.id} variants={itemVariants}>
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-5">
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div>
                    <p className="font-semibold text-white text-sm">{sms.to}</p>
                    <p className="text-xs text-white/40 mt-0.5">{sms.date}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-white/40">Delivered</p>
                    <p className="text-sm font-bold" style={{ color: '#45D15A' }}>{sms.delivered}</p>
                  </div>
                </div>
                <p className="text-sm text-white/70 bg-white/5 rounded-lg p-3">{sms.message}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </motion.div>
      <AnimatePresence>
        {showCompose && <ComposeModal onClose={() => setShowCompose(false)} type="SMS" />}
      </AnimatePresence>
    </>
  );
}

function WhatsAppTab() {
  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-white/50">{WHATSAPP_MSGS.length} groups managed</p>
        <Button size="sm" className="gap-2" style={{ backgroundColor: '#25D366', color: '#fff' }}>
          <MessageSquare size={14} /> New Message
        </Button>
      </div>
      {WHATSAPP_MSGS.map((msg) => (
        <motion.div key={msg.id} variants={itemVariants}>
          <Card className="border-0 shadow-sm card-hover cursor-pointer" style={{ backgroundColor: '#10291D' }}>
            <CardContent className="p-5">
              <div className="flex items-start gap-4">
                <div className="w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0"
                  style={{ backgroundColor: '#25D36620' }}>
                  <MessageSquare size={18} style={{ color: '#25D366' }} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <p className="font-semibold text-white text-sm">{msg.group}</p>
                    <span className="text-xs text-white/30">{msg.date} {msg.time}</span>
                  </div>
                  <p className="text-xs text-white/50 mt-0.5">Sent by: {msg.sender}</p>
                  <p className="text-sm text-white/70 mt-2 truncate">{msg.message}</p>
                  <div className="flex items-center gap-1 mt-2">
                    <CheckCheck size={14} style={{ color: '#25D366' }} />
                    <span className="text-xs text-white/40">{msg.read} read</span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </motion.div>
  );
}

function NotificationsTab() {
  const notifs = [
    { id: 1, title: 'Payment Received', desc: 'John Kamau paid KES 28,500 for July levy', time: '2 min ago', type: 'success', read: false },
    { id: 2, title: 'Maintenance Request', desc: 'New work order raised for Unit A201 — Plumbing', time: '15 min ago', type: 'info', read: false },
    { id: 3, title: 'Security Alert', desc: 'Unregistered vehicle at Gate A', time: '32 min ago', type: 'warning', read: false },
    { id: 4, title: 'AGM Reminder', desc: 'Annual General Meeting in 27 days', time: '1 hr ago', type: 'info', read: true },
    { id: 5, title: 'Arrears Escalation', desc: 'Unit B101 — 3 months outstanding. Auto-notice sent.', time: '3 hrs ago', type: 'danger', read: true },
  ];
  const typeColor: Record<string, string> = { success: '#45D15A', info: '#2DB7FF', warning: '#F9B233', danger: '#FF5252' };
  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-sm text-white/50">{notifs.filter(n => !n.read).length} unread notifications</p>
        <Button size="sm" variant="ghost" className="text-xs text-white/50 hover:text-white">Mark all read</Button>
      </div>
      {notifs.map((n) => (
        <motion.div key={n.id} variants={itemVariants}>
          <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D', opacity: n.read ? 0.7 : 1 }}>
            <CardContent className="p-4 flex items-start gap-3">
              <div className="w-2 h-2 rounded-full mt-2 flex-shrink-0" style={{ backgroundColor: n.read ? 'transparent' : typeColor[n.type] }} />
              <div className="flex-1">
                <p className="font-semibold text-white text-sm">{n.title}</p>
                <p className="text-xs text-white/50 mt-0.5">{n.desc}</p>
                <p className="text-xs text-white/30 mt-1">{n.time}</p>
              </div>
              <div className="w-2 h-2 rounded-full mt-2 flex-shrink-0" style={{ backgroundColor: typeColor[n.type] }} />
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </motion.div>
  );
}

export default function CommunicationsPage() {
  const [activeTab, setActiveTab] = useState<Tab>('AI Email');

  return (
    <AppLayout activeRoute="/communications">
      <PageTransition>
        <div className="space-y-6">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #2DB7FF, #0080CC)' }}>
                <Mail size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">Communications</h1>
                <p className="text-sm text-white/50">AI Email · SMS · WhatsApp · Notifications</p>
              </div>
            </div>
          </div>

          <div className="flex gap-1 p-1 rounded-xl" style={{ backgroundColor: '#10291D' }}>
            {TABS.map((tab) => (
              <button key={tab} onClick={() => setActiveTab(tab)}
                className="flex-1 py-2 px-3 rounded-lg text-sm font-medium transition-all duration-200"
                style={activeTab === tab ? { backgroundColor: '#45D15A', color: '#07140D' } : { color: 'rgba(255,255,255,0.5)' }}>
                {tab}
              </button>
            ))}
          </div>

          <AnimatePresence mode="wait">
            <motion.div key={activeTab} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.2 }}>
              {activeTab === 'AI Email' && <EmailTab />}
              {activeTab === 'SMS' && <SMSTab />}
              {activeTab === 'WhatsApp' && <WhatsAppTab />}
              {activeTab === 'Notifications' && <NotificationsTab />}
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
