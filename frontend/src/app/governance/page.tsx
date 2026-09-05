'use client';
import React, { useEffect, useState } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent } from '@/components/ui/card';

import { Button } from '@/components/ui/button';
import {
  Gavel,
  Users,
  Vote,
  Calendar,
  CheckCircle,
  XCircle,
  Plus,
  ChevronRight,
  FileText,
  TrendingUp,
  Award,
  AlertCircle,
  Download,
  Eye,
} from 'lucide-react';
import { governanceApi, type BoardMeeting, type Resolution } from '@/lib/api/governance';

const TABS = ['Board', 'Committees', 'Voting', 'Meetings', 'Resolutions'] as const;
type Tab = (typeof TABS)[number];

const BOARD_MEMBERS = [
  {
    id: 1,
    name: 'Dr. James Kariuki',
    role: 'Chairperson',
    since: '2023-01',
    term: '2025-12',
    status: 'active',
    avatar: 'JK',
    attendance: 95,
  },
  {
    id: 2,
    name: 'Mrs. Grace Wanjiku',
    role: 'Vice Chairperson',
    since: '2023-01',
    term: '2025-12',
    status: 'active',
    avatar: 'GW',
    attendance: 88,
  },
  {
    id: 3,
    name: 'Mr. Peter Mwangi',
    role: 'Secretary',
    since: '2023-01',
    term: '2025-12',
    status: 'active',
    avatar: 'PM',
    attendance: 92,
  },
  {
    id: 4,
    name: 'Ms. Amina Hassan',
    role: 'Treasurer',
    since: '2023-01',
    term: '2025-12',
    status: 'active',
    avatar: 'AH',
    attendance: 85,
  },
  {
    id: 5,
    name: 'Mr. David Ochieng',
    role: 'Member',
    since: '2023-01',
    term: '2025-12',
    status: 'active',
    avatar: 'DO',
    attendance: 78,
  },
  {
    id: 6,
    name: 'Mrs. Priya Patel',
    role: 'Member',
    since: '2023-01',
    term: '2025-12',
    status: 'active',
    avatar: 'PP',
    attendance: 90,
  },
];

const COMMITTEES = [
  {
    id: 1,
    name: 'Finance Committee',
    chair: 'Mrs. Grace Wanjiku',
    members: 4,
    status: 'active',
    nextMeeting: '2026-07-25',
    tasks: 3,
  },
  {
    id: 2,
    name: 'Security Committee',
    chair: 'Mr. David Ochieng',
    members: 3,
    status: 'active',
    nextMeeting: '2026-07-22',
    tasks: 5,
  },
  {
    id: 3,
    name: 'Maintenance Committee',
    chair: 'Mr. Peter Mwangi',
    members: 5,
    status: 'active',
    nextMeeting: '2026-07-28',
    tasks: 7,
  },
  {
    id: 4,
    name: 'Social Committee',
    chair: 'Ms. Amina Hassan',
    members: 6,
    status: 'active',
    nextMeeting: '2026-08-01',
    tasks: 2,
  },
];

const VOTES = [
  {
    id: 1,
    title: 'Approve 2026/27 Annual Budget — KES 12.4M',
    status: 'active',
    deadline: '2026-07-25',
    yes: 67,
    no: 18,
    abstain: 5,
    total: 90,
    quorum: 60,
  },
  {
    id: 2,
    title: 'Increase Monthly Service Charge by 8%',
    status: 'active',
    deadline: '2026-07-30',
    yes: 42,
    no: 38,
    abstain: 10,
    total: 90,
    quorum: 60,
  },
  {
    id: 3,
    title: 'Appoint New Security Firm — SecureGuard Ltd',
    status: 'closed',
    deadline: '2026-07-10',
    yes: 72,
    no: 12,
    abstain: 6,
    total: 90,
    quorum: 60,
  },
  {
    id: 4,
    title: 'Approve Borehole Drilling Project',
    status: 'closed',
    deadline: '2026-06-30',
    yes: 81,
    no: 5,
    abstain: 4,
    total: 90,
    quorum: 60,
  },
];

const MEETINGS = [
  {
    id: 1,
    title: 'AGM 2026 — Annual General Meeting',
    type: 'AGM',
    date: '2026-08-15',
    time: '10:00 AM',
    venue: 'Community Hall',
    status: 'upcoming',
    attendees: 0,
    quorum: 45,
  },
  {
    id: 2,
    title: 'Board Meeting — July 2026',
    type: 'Board',
    date: '2026-07-22',
    time: '6:00 PM',
    venue: 'Boardroom',
    status: 'upcoming',
    attendees: 0,
    quorum: 4,
  },
  {
    id: 3,
    title: 'Finance Committee Review',
    type: 'Committee',
    date: '2026-07-25',
    time: '4:00 PM',
    venue: 'Zoom',
    status: 'upcoming',
    attendees: 0,
    quorum: 3,
  },
  {
    id: 4,
    title: 'Board Meeting — June 2026',
    type: 'Board',
    date: '2026-06-24',
    time: '6:00 PM',
    venue: 'Boardroom',
    status: 'completed',
    attendees: 6,
    quorum: 4,
  },
  {
    id: 5,
    title: 'EGM — Security Upgrade',
    type: 'EGM',
    date: '2026-06-10',
    time: '7:00 PM',
    venue: 'Community Hall',
    status: 'completed',
    attendees: 58,
    quorum: 45,
  },
];

const RESOLUTIONS = [
  {
    id: 1,
    ref: 'RES-2026-001',
    title: 'Approval of 2025/26 Audited Accounts',
    date: '2026-06-24',
    status: 'passed',
    votes: '6-0',
    category: 'Finance',
  },
  {
    id: 2,
    ref: 'RES-2026-002',
    title: 'Appointment of SecureGuard Ltd as Security Provider',
    date: '2026-07-10',
    status: 'passed',
    votes: '72-12',
    category: 'Security',
  },
  {
    id: 3,
    ref: 'RES-2026-003',
    title: 'Approval of Borehole Drilling — Block C',
    date: '2026-06-30',
    status: 'passed',
    votes: '81-5',
    category: 'Infrastructure',
  },
  {
    id: 4,
    ref: 'RES-2026-004',
    title: 'Amendment to Visitor Policy — Night Access',
    date: '2026-05-15',
    status: 'passed',
    votes: '5-1',
    category: 'Policy',
  },
  {
    id: 5,
    ref: 'RES-2026-005',
    title: 'Increase Penalty Rate for Late Payments',
    date: '2026-04-20',
    status: 'deferred',
    votes: '3-3',
    category: 'Finance',
  },
];

const containerVariants = { hidden: {}, visible: { transition: { staggerChildren: 0.07 } } };
const itemVariants = {
  hidden: { opacity: 0, y: 14 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { bg: string; color: string; label: string }> = {
    active: { bg: 'rgba(69,209,90,0.15)', color: '#45D15A', label: 'Active' },
    closed: { bg: 'rgba(249,178,51,0.15)', color: '#F9B233', label: 'Closed' },
    upcoming: { bg: 'rgba(45,183,255,0.15)', color: '#2DB7FF', label: 'Upcoming' },
    completed: { bg: 'rgba(201,206,214,0.15)', color: '#C9CED6', label: 'Completed' },
    passed: { bg: 'rgba(69,209,90,0.15)', color: '#45D15A', label: 'Passed' },
    deferred: { bg: 'rgba(249,178,51,0.15)', color: '#F9B233', label: 'Deferred' },
    failed: { bg: 'rgba(255,82,82,0.15)', color: '#FF5252', label: 'Failed' },
  };
  const s = map[status] ?? { bg: 'rgba(201,206,214,0.15)', color: '#C9CED6', label: status };
  return (
    <span
      className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold"
      style={{ backgroundColor: s.bg, color: s.color }}
    >
      {s.label}
    </span>
  );
}

function BoardTab({ members }: { members: typeof BOARD_MEMBERS }) {
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'Board Members', value: String(members.length), icon: Users, color: '#45D15A' },
          { label: 'Committees', value: '4', icon: Award, color: '#2DB7FF' },
          { label: 'Avg Attendance', value: '88%', icon: TrendingUp, color: '#F9B233' },
          { label: 'Open Tasks', value: '17', icon: AlertCircle, color: '#FF5252' },
        ].map(kpi => (
          <motion.div key={kpi.label} variants={itemVariants}>
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-4 flex items-center gap-3">
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center"
                  style={{ backgroundColor: `${kpi.color}20` }}
                >
                  <kpi.icon size={18} style={{ color: kpi.color }} />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">{kpi.value}</p>
                  <p className="text-xs text-white/50">{kpi.label}</p>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {members.map(m => (
          <motion.div key={m.id} variants={itemVariants}>
            <Card
              className="border-0 shadow-sm card-hover cursor-pointer"
              style={{ backgroundColor: '#10291D' }}
            >
              <CardContent className="p-5">
                <div className="flex items-start gap-4">
                  <div
                    className="w-12 h-12 rounded-full flex items-center justify-center text-sm font-bold text-white flex-shrink-0"
                    style={{ background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }}
                  >
                    {m.avatar}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-semibold text-white text-sm truncate">{m.name}</p>
                    <p className="text-xs text-white/50 mt-0.5">{m.role}</p>
                    <div className="flex items-center gap-2 mt-2">
                      <StatusBadge status={m.status} />
                      <span className="text-xs text-white/40">Term: {m.term}</span>
                    </div>
                    <div className="mt-3">
                      <div className="flex justify-between text-xs text-white/50 mb-1">
                        <span>Attendance</span>
                        <span className="font-semibold" style={{ color: '#45D15A' }}>
                          {m.attendance}%
                        </span>
                      </div>
                      <div className="h-1.5 rounded-full bg-white/10">
                        <div
                          className="h-full rounded-full"
                          style={{ width: `${m.attendance}%`, backgroundColor: '#45D15A' }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>
    </motion.div>
  );
}

function CommitteesTab() {
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      {COMMITTEES.map(c => (
        <motion.div key={c.id} variants={itemVariants}>
          <Card className="border-0 shadow-sm card-hover" style={{ backgroundColor: '#10291D' }}>
            <CardContent className="p-5">
              <div className="flex items-center justify-between flex-wrap gap-3">
                <div className="flex items-center gap-4">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center"
                    style={{ backgroundColor: 'rgba(69,209,90,0.15)' }}
                  >
                    <Users size={18} style={{ color: '#45D15A' }} />
                  </div>
                  <div>
                    <p className="font-semibold text-white">{c.name}</p>
                    <p className="text-xs text-white/50 mt-0.5">
                      Chair: {c.chair} · {c.members} members
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <p className="text-xs text-white/40">Next Meeting</p>
                    <p className="text-sm font-semibold text-white">{c.nextMeeting}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-white/40">Open Tasks</p>
                    <p className="text-sm font-bold" style={{ color: '#F9B233' }}>
                      {c.tasks}
                    </p>
                  </div>
                  <StatusBadge status={c.status} />
                  <Button size="sm" variant="ghost" className="text-white/60 hover:text-white">
                    <ChevronRight size={16} />
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </motion.div>
  );
}

function VotingTab({ votes }: { votes: typeof VOTES }) {
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div className="flex justify-between items-center">
        <p className="text-sm text-white/50">
          {votes.filter(v => v.status === 'active').length} active votes ·{' '}
          {votes.filter(v => v.status === 'closed').length} closed
        </p>
        <Button
          size="sm"
          className="gap-2"
          style={{ backgroundColor: '#45D15A', color: '#07140D' }}
        >
          <Plus size={14} /> New Vote
        </Button>
      </div>
      {votes.map(v => {
        const total = v.yes + v.no + v.abstain;
        const yesP = total > 0 ? Math.round((v.yes / total) * 100) : 0;
        const noP = total > 0 ? Math.round((v.no / total) * 100) : 0;
        return (
          <motion.div key={v.id} variants={itemVariants}>
            <Card className="border-0 shadow-sm" style={{ backgroundColor: '#10291D' }}>
              <CardContent className="p-5 space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1">
                    <p className="font-semibold text-white text-sm">{v.title}</p>
                    <p className="text-xs text-white/40 mt-1">
                      Deadline: {v.deadline} · Quorum: {v.quorum}/{v.total}
                    </p>
                  </div>
                  <StatusBadge status={v.status} />
                </div>
                <div className="space-y-2">
                  <div className="flex items-center gap-3">
                    <span className="text-xs text-white/50 w-14">Yes ({v.yes})</span>
                    <div className="flex-1 h-2 rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full transition-all"
                        style={{ width: `${yesP}%`, backgroundColor: '#45D15A' }}
                      />
                    </div>
                    <span className="text-xs font-bold" style={{ color: '#45D15A' }}>
                      {yesP}%
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs text-white/50 w-14">No ({v.no})</span>
                    <div className="flex-1 h-2 rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full transition-all"
                        style={{ width: `${noP}%`, backgroundColor: '#FF5252' }}
                      />
                    </div>
                    <span className="text-xs font-bold" style={{ color: '#FF5252' }}>
                      {noP}%
                    </span>
                  </div>
                </div>
                {v.status === 'active' && (
                  <div className="flex gap-2 pt-1">
                    <Button
                      size="sm"
                      className="gap-1.5 flex-1"
                      style={{ backgroundColor: '#45D15A', color: '#07140D' }}
                    >
                      <CheckCircle size={13} /> Vote Yes
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      className="gap-1.5 flex-1 border-white/20 text-white/70 hover:text-white"
                    >
                      <XCircle size={13} /> Vote No
                    </Button>
                    <Button size="sm" variant="ghost" className="text-white/40 hover:text-white">
                      Abstain
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        );
      })}
    </motion.div>
  );
}

function MeetingsTab({ meetings }: { meetings: typeof MEETINGS }) {
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div className="flex justify-between items-center">
        <p className="text-sm text-white/50">
          {meetings.filter(m => m.status === 'upcoming').length} upcoming ·{' '}
          {meetings.filter(m => m.status === 'completed').length} completed
        </p>
        <Button
          size="sm"
          className="gap-2"
          style={{ backgroundColor: '#45D15A', color: '#07140D' }}
        >
          <Plus size={14} /> Schedule Meeting
        </Button>
      </div>
      {meetings.map(m => (
        <motion.div key={m.id} variants={itemVariants}>
          <Card className="border-0 shadow-sm card-hover" style={{ backgroundColor: '#10291D' }}>
            <CardContent className="p-5">
              <div className="flex items-center justify-between flex-wrap gap-3">
                <div className="flex items-center gap-4">
                  <div
                    className="w-12 h-12 rounded-xl flex flex-col items-center justify-center text-center flex-shrink-0"
                    style={{ backgroundColor: 'rgba(45,183,255,0.15)' }}
                  >
                    <Calendar size={16} style={{ color: '#2DB7FF' }} />
                    <span className="text-xs font-bold text-white mt-0.5">
                      {m.date.split('-')[2]}
                    </span>
                  </div>
                  <div>
                    <p className="font-semibold text-white text-sm">{m.title}</p>
                    <p className="text-xs text-white/50 mt-0.5">
                      {m.date} · {m.time} · {m.venue}
                    </p>
                    <div className="flex items-center gap-2 mt-1.5">
                      <span
                        className="text-xs px-2 py-0.5 rounded-full"
                        style={{ backgroundColor: 'rgba(45,183,255,0.15)', color: '#2DB7FF' }}
                      >
                        {m.type}
                      </span>
                      <span className="text-xs text-white/40">Quorum: {m.quorum}</span>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge status={m.status} />
                  {m.status === 'upcoming' ? (
                    <Button
                      size="sm"
                      className="gap-1.5"
                      style={{ backgroundColor: '#45D15A', color: '#07140D' }}
                    >
                      <FileText size={13} /> Agenda
                    </Button>
                  ) : (
                    <Button
                      size="sm"
                      variant="ghost"
                      className="gap-1.5 text-white/60 hover:text-white"
                    >
                      <Eye size={13} /> Minutes
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </motion.div>
  );
}

function ResolutionsTab({ resolutions }: { resolutions: typeof RESOLUTIONS }) {
  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div className="flex justify-between items-center">
        <p className="text-sm text-white/50">{resolutions.length} resolutions on record</p>
        <Button
          size="sm"
          variant="outline"
          className="gap-2 border-white/20 text-white/70 hover:text-white"
        >
          <Download size={14} /> Export PDF
        </Button>
      </div>
      <Card className="border-0 shadow-sm overflow-hidden" style={{ backgroundColor: '#10291D' }}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                {['Reference', 'Resolution', 'Date', 'Category', 'Votes', 'Status'].map(h => (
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
              {resolutions.map((r, i) => (
                <motion.tr
                  key={r.id}
                  variants={itemVariants}
                  className="transition-colors hover:bg-white/5"
                  style={{
                    borderBottom:
                      i < resolutions.length - 1 ? '1px solid rgba(255,255,255,0.05)' : 'none',
                  }}
                >
                  <td className="px-4 py-3 font-mono text-xs" style={{ color: '#45D15A' }}>
                    {r.ref}
                  </td>
                  <td className="px-4 py-3 text-white/80 max-w-xs truncate">{r.title}</td>
                  <td className="px-4 py-3 text-white/50">{r.date}</td>
                  <td className="px-4 py-3">
                    <span
                      className="text-xs px-2 py-0.5 rounded-full"
                      style={{ backgroundColor: 'rgba(45,183,255,0.15)', color: '#2DB7FF' }}
                    >
                      {r.category}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-white/60 font-mono text-xs">{r.votes}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={r.status} />
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </motion.div>
  );
}

export default function GovernancePage() {
  const [activeTab, setActiveTab] = useState<Tab>('Board');
  const [boardMembers, setBoardMembers] = useState(BOARD_MEMBERS);
  const [meetings, setMeetings] = useState(MEETINGS);
  const [votes, setVotes] = useState(VOTES);
  const [resolutions, setResolutions] = useState(RESOLUTIONS);
  const [usingMock, setUsingMock] = useState(false);

  useEffect(() => {
    Promise.all([
      governanceApi.listMeetings(),
      governanceApi.listResolutions(),
      governanceApi.listBoardRoles(),
    ])
      .then(([liveMeetings, liveResolutions, boardRoles]) => {
        if (liveMeetings.length > 0) {
          setMeetings(
            liveMeetings.map((m: BoardMeeting) => {
              const date = m.date.slice(0, 10);
              const time = new Date(m.date).toLocaleTimeString('en-KE', {
                hour: '2-digit',
                minute: '2-digit',
              });
              return {
                id: m.id,
                title: m.title,
                type: m.meeting_type.toUpperCase(),
                date,
                time,
                venue: m.location ?? 'TBD',
                status: m.status === 'completed' ? 'completed' : 'upcoming',
                attendees: 0,
                quorum: 4,
              };
            })
          );
        }

        if (liveResolutions.length > 0) {
          setVotes(
            liveResolutions.map((r: Resolution) => ({
              id: r.id,
              title: r.title,
              status: r.status === 'voting' || r.status === 'draft' ? 'active' : 'closed',
              deadline: '—',
              yes: r.votesFor,
              no: r.votesAgainst,
              abstain: r.votesAbstain,
              total: r.votesFor + r.votesAgainst + r.votesAbstain,
              quorum: 60,
            }))
          );

          setResolutions(
            liveResolutions.map((r: Resolution) => ({
              id: r.id,
              ref: `RES-${new Date().getFullYear()}-${String(r.id).padStart(3, '0')}`,
              title: r.title,
              date: '—',
              status:
                r.status === 'approved'
                  ? 'passed'
                  : r.status === 'rejected'
                    ? 'failed'
                    : r.status === 'voting'
                      ? 'active'
                      : 'deferred',
              votes: `${r.votesFor}-${r.votesAgainst}`,
              category: 'Governance',
            }))
          );
        }

        const roles = boardRoles as Array<{
          id: number;
          member_id: string;
          role_name: string;
          start_date: string;
          end_date?: string | null;
          is_active?: boolean;
        }>;

        if (roles.length > 0) {
          setBoardMembers(
            roles.map(role => ({
              id: role.id,
              name: `Member ${role.member_id.slice(0, 8)}`,
              role: role.role_name,
              since: role.start_date?.slice(0, 7) ?? '—',
              term: role.end_date?.slice(0, 7) ?? '—',
              status: role.is_active === false ? 'inactive' : 'active',
              avatar: role.role_name.slice(0, 2).toUpperCase(),
              attendance: 85,
            }))
          );
        }

        setUsingMock(false);
      })
      .catch(() => setUsingMock(true));
  }, []);

  return (
    <AppLayout activeRoute="/governance">
      <PageTransition>
        <div className="space-y-6">
          {/* Header */}
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #45D15A, #2FA84F)' }}
              >
                <Gavel size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">Governance</h1>
                <p className="text-sm text-white/50">
                  Board · Committees · Voting · Meetings · Resolutions
                </p>
              </div>
            </div>
            <Button
              size="sm"
              className="gap-2"
              style={{ backgroundColor: '#45D15A', color: '#07140D' }}
            >
              <Plus size={14} /> New Resolution
            </Button>
          </div>

          {/* Tabs */}
          {usingMock && (
            <p className="text-xs text-amber-400/80">
              Showing demo governance data — connect to the backend for live meetings and
              resolutions.
            </p>
          )}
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

          {/* Tab Content */}
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              {activeTab === 'Board' && <BoardTab members={boardMembers} />}
              {activeTab === 'Committees' && <CommitteesTab />}
              {activeTab === 'Voting' && <VotingTab votes={votes} />}
              {activeTab === 'Meetings' && <MeetingsTab meetings={meetings} />}
              {activeTab === 'Resolutions' && <ResolutionsTab resolutions={resolutions} />}
            </motion.div>
          </AnimatePresence>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
