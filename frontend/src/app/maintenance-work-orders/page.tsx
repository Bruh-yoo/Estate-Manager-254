/**
 * SilverBirch Estate Manager — Maintenance Work Orders
 * Updated: PageTransition + shadcn/ui imports available to child components
 */
import React from 'react';
import AppLayout from '@/components/AppLayout';
import MaintenanceContent from './components/MaintenanceContent';
import PageTransition from '@/components/ui/PageTransition';

export default function MaintenanceWorkOrdersPage() {
  return (
    <AppLayout activeRoute="/maintenance-work-orders">
      <PageTransition>
        <MaintenanceContent />
      </PageTransition>
    </AppLayout>
  );
}
