/**
 * SilverBirch Estate Manager — Security Portal
 * Updated: shadcn/ui components + Framer Motion animations
 */
'use client';
import React, { useEffect, useState } from 'react';
import AppLayout from '@/components/AppLayout';
import {
  Camera,
  Shield,
  AlertTriangle,
  Users,
  CheckCircle,
  XCircle,
  Clock,
  Wifi,
  WifiOff,
  type LucideIcon,
} from 'lucide-react';
import {
  securityApi,
  type SecurityIncident,
  type VisitorLog,
  type CCTVCamera,
} from '@/lib/api/security';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import PageTransition from '@/components/ui/PageTransition';
import Icon from '@/components/ui/AppIcon';

const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.08 } },
};
const cardVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

function CameraCard({ camera }: { camera: CCTVCamera }) {
  const statusMap: Record<string, { label: string; color: string; Icon: LucideIcon }> = {
    online: { label: 'Live', color: '#4CAF50', Icon: Wifi },
    offline: { label: 'Offline', color: '#E53935', Icon: WifiOff },
    maintenance: { label: 'Maintenance', color: '#FFC107', Icon: Clock },
    recording: { label: 'Recording', color: '#2196F3', Icon: Camera },
  };
  const s = statusMap[camera.status] ?? statusMap.offline;

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      transition={{ type: 'spring', stiffness: 300, damping: 20 }}
    >
      <Card className="overflow-hidden">
        <div
          className="aspect-video flex items-center justify-center relative"
          style={{ backgroundColor: camera.status === 'online' ? '#0D1F17' : '#1a1a1a' }}
        >
          {camera.status === 'online' ? (
            <>
              <Camera size={32} className="text-white/20" />
              <div
                className="absolute top-2 left-2 flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold text-white"
                style={{ backgroundColor: 'rgba(229,57,53,0.8)' }}
              >
                <span className="w-1.5 h-1.5 rounded-full bg-white animate-pulse" />
                LIVE
              </div>
            </>
          ) : (
            <div className="text-center">
              <div
                className="mx-auto mb-1"
                style={{
                  color: s.color,
                  width: 24,
                  height: 24,
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <s.Icon size={24} />
              </div>
              <p className="text-xs font-semibold" style={{ color: s.color }}>
                {s.label}
              </p>
            </div>
          )}
        </div>
        <CardContent className="p-3">
          <p className="text-sm font-semibold text-foreground">{camera.name}</p>
          <p className="text-xs text-muted-foreground">{camera.location}</p>
          <div className="flex items-center gap-1 mt-1">
            <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: s.color }} />
            <span className="text-xs" style={{ color: s.color }}>
              {s.label}
            </span>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

function IncidentSeverityBadge({ severity }: { severity: SecurityIncident['severity'] }) {
  const variantMap: Record<
    SecurityIncident['severity'],
    'success' | 'warning' | 'warning' | 'destructive'
  > = {
    low: 'success',
    medium: 'warning',
    high: 'warning',
    critical: 'destructive',
  };
  return (
    <Badge variant={variantMap[severity]} className="capitalize">
      {severity}
    </Badge>
  );
}

export default function SecurityPortalPage() {
  const [incidents, setIncidents] = useState<SecurityIncident[]>([]);
  const [visitors, setVisitors] = useState<VisitorLog[]>([]);
  const [cameras, setCameras] = useState<CCTVCamera[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      securityApi.listIncidents(),
      securityApi.listVisitors(),
      securityApi.listCameras(),
    ])
      .then(([incResults, visResults, camResults]) => {
        const inc = incResults || [];
        const vis = visResults || [];
        const cam = camResults || [];

        setIncidents(inc);
        setVisitors(vis);
        setCameras(cam);

        setLoadError(null);
        setLoading(false);
      })
      .catch(err => {
        console.error('Failed to load security data', err);
        setIncidents([]);
        setVisitors([]);
        setCameras([]);
        setLoadError('Unable to load security data from the backend.');
        setLoading(false);
      });
  }, []);

  // KPI values are derived from the live backend data loaded above.
  // Backend gap: there is no gate-status endpoint, so the old hardcoded
  // 'Gate Status: Active' card was replaced with a real "Checked In Now"
  // figure derived from the visitor gate entries.
  const onlineCameras = cameras.filter(c => c.status === 'online' || c.status === 'recording');
  const offlineCameras = cameras.filter(c => c.status === 'offline' || c.status === 'maintenance');
  const openIncidents = incidents.filter(i => i.status !== 'resolved' && i.status !== 'closed');
  const investigatingIncidents = incidents.filter(i => i.status === 'investigating');
  const today = new Date().toDateString();
  const todayVisitors = visitors.filter(v => new Date(v.check_in).toDateString() === today);
  const checkedInVisitors = visitors.filter(v => v.status === 'checked_in');

  const kpiData = [
    {
      label: 'Cameras Online',
      value: `${onlineCameras.length}/${cameras.length}`,
      sub: `${offlineCameras.length} offline/maintenance`,
      icon: Camera,
      color: '#35A839',
    },
    {
      label: 'Open Incidents',
      value: String(openIncidents.length),
      sub: `${investigatingIncidents.length} investigating`,
      icon: AlertTriangle,
      color: '#E53935',
    },
    {
      label: "Today's Visitors",
      value: String(todayVisitors.length),
      sub: `${checkedInVisitors.length} currently checked in`,
      icon: Users,
      color: '#013220',
    },
    {
      label: 'Checked In Now',
      value: String(checkedInVisitors.length),
      sub: 'Visitors on the premises',
      icon: Shield,
      color: '#4CAF50',
    },
  ];

  return (
    <AppLayout activeRoute="/security-portal">
      <PageTransition>
        <div className="space-y-6">
          {/* Header */}
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-foreground">Security Portal</h1>
              <p className="text-sm text-muted-foreground mt-0.5">
                CCTV monitoring, incidents, and visitor gate logs
              </p>
            </div>
            <Badge variant={loadError ? 'destructive' : 'outline'} className="text-xs">
              {loading ? 'Syncing...' : loadError ? 'Backend unavailable' : 'Live security data'}
            </Badge>
          </div>

          {/* KPI Cards */}
          <motion.div
            className="grid grid-cols-2 lg:grid-cols-4 gap-4"
            variants={containerVariants}
            initial="hidden"
            animate="visible"
          >
            {kpiData.map(card => {
              const Icon = card.icon;
              return (
                <motion.div key={card.label} variants={cardVariants} whileHover={{ y: -2 }}>
                  <Card>
                    <CardContent className="p-5">
                      <div
                        className="w-9 h-9 rounded-lg flex items-center justify-center mb-3"
                        style={{ backgroundColor: `${card.color}20`, color: card.color }}
                      >
                        <Icon size={18} />
                      </div>
                      <p className="metric-label mb-1">{card.label}</p>
                      <p className="text-2xl font-bold font-tabular text-foreground">
                        {card.value}
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">{card.sub}</p>
                    </CardContent>
                  </Card>
                </motion.div>
              );
            })}
          </motion.div>

          {/* CCTV Camera Grid */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <CardTitle className="text-base flex items-center gap-2">
                <Camera size={16} /> CCTV Camera Grid
              </CardTitle>
              <span className="text-xs text-muted-foreground">
                {loadError
                  ? 'Connect the security backend for live streams'
                  : 'Camera registry from backend'}
              </span>
            </CardHeader>
            <CardContent className="pt-0">
              {loading ? (
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                  {[1, 2, 3, 4, 5, 6].map(i => (
                    <Skeleton key={i} className="aspect-video w-full" />
                  ))}
                </div>
              ) : (
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                  {cameras.map((cam: any) => (
                    <CameraCard key={cam.id} camera={cam} />
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Incidents & Visitor Logs */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <AlertTriangle size={16} /> Incidents
                </CardTitle>
                <Button size="sm">+ Report</Button>
              </CardHeader>
              <CardContent className="pt-0">
                {loading ? (
                  <div className="space-y-3">
                    {[1, 2, 3].map(i => (
                      <Skeleton key={i} className="h-20 w-full" />
                    ))}
                  </div>
                ) : (
                  <div className="space-y-3">
                    {incidents.map((inc: any) => (
                      <motion.div
                        key={inc.id}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        className="p-3 rounded-lg border border-border"
                      >
                        <div className="flex items-start justify-between gap-2 mb-1">
                          <p className="text-sm font-semibold text-foreground">{inc.type}</p>
                          <IncidentSeverityBadge severity={inc.severity} />
                        </div>
                        <p className="text-xs text-muted-foreground">{inc.description}</p>
                        <div className="flex items-center gap-3 mt-2">
                          <span className="text-xs text-muted-foreground">{inc.location}</span>
                          <span
                            className={`text-xs font-semibold ${inc.status === 'resolved' ? 'text-success' : inc.status === 'investigating' ? 'text-warning' : 'text-danger'}`}
                          >
                            {inc.status.charAt(0).toUpperCase() + inc.status.slice(1)}
                          </span>
                        </div>
                      </motion.div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Users size={16} /> Gate / Visitor Log
                </CardTitle>
                <Button size="sm">+ Log Visitor</Button>
              </CardHeader>
              <CardContent className="pt-0">
                {loading ? (
                  <div className="space-y-3">
                    {[1, 2, 3].map(i => (
                      <Skeleton key={i} className="h-16 w-full" />
                    ))}
                  </div>
                ) : (
                  <div className="space-y-3">
                    {visitors.map((v: VisitorLog) => (
                      <motion.div
                        key={v.id}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        className="p-3 rounded-lg border border-border"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-sm font-semibold text-foreground">
                              {v.visitor_name}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              Unit {v.host_unit} — {v.purpose}
                            </p>
                            {v.vehicle_reg && (
                              <p className="text-xs text-muted-foreground">🚗 {v.vehicle_reg}</p>
                            )}
                          </div>
                          <div className="text-right">
                            <Badge
                              variant={
                                v.status === 'checked_in'
                                  ? 'success'
                                  : v.status === 'checked_out'
                                    ? 'muted'
                                    : 'destructive'
                              }
                              className="text-xs"
                            >
                              {v.status === 'checked_in' ? (
                                <CheckCircle size={10} />
                              ) : (
                                <XCircle size={10} />
                              )}
                              {v.status.replace('_', ' ')}
                            </Badge>
                            <p className="text-xs text-muted-foreground mt-1">
                              {new Date(v.check_in).toLocaleTimeString('en-KE', {
                                hour: '2-digit',
                                minute: '2-digit',
                              })}
                            </p>
                          </div>
                        </div>
                      </motion.div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
