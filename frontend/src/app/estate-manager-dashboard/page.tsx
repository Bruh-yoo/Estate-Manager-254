/**
 * SilverBirch Estate Manager — Estate Manager Dashboard Page
 * Updated: Framer Motion page transition wrapper
 */
import React from 'react';
import AppLayout from '@/components/AppLayout';
import DashboardHeader from './components/DashboardHeader';
import KPIBentoGrid from './components/KPIBentoGrid';
import DashboardCharts from './components/DashboardCharts';
import ActivityFeed from './components/ActivityFeed';
import QuickActions from './components/QuickActions';
import AlertsBanner from './components/AlertsBanner';
import PageTransition from '@/components/ui/PageTransition';

export default function EstateManagerDashboard() {
  return (
    <AppLayout activeRoute="/estate-manager-dashboard">
      <PageTransition>
        <div className="space-y-6">
          <DashboardHeader />
          <AlertsBanner />
          <KPIBentoGrid />
          <DashboardCharts />
          <div className="grid grid-cols-1 lg:grid-cols-3 xl:grid-cols-3 2xl:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              <ActivityFeed />
            </div>
            <div>
              <QuickActions />
            </div>
          </div>
        </div>
      </PageTransition>
    </AppLayout>
  );
}
