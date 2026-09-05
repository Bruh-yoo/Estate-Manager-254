/**
 * SilverBirch Estate Manager — Financial Management Page
 * Updated: PageTransition wrapper
 */
import React from 'react';
import AppLayout from '@/components/AppLayout';
import FinancialContent from './components/FinancialContent';
import PageTransition from '@/components/ui/PageTransition';

export default function FinancialManagementPage() {
  return (
    <AppLayout activeRoute="/financial-management">
      <PageTransition>
        <FinancialContent />
      </PageTransition>
    </AppLayout>
  );
}
