/**
 * SilverBirch Estate Manager — Mock / Seed Data
 *
 * Used for:
 *  - Demo credentials on the login page
 *  - Fallback data when backend is unavailable
 *  - Mock modules (board, security, maintenance) that have no backend yet
 *
 * Kenyan context: KES currency, Nairobi addresses, M-Pesa references.
 */

import type { Unit, WorkOrder, Transaction, Notice } from '@/types';

// ─── Demo Credentials ─────────────────────────────────────────────────────────

export const DEMO_CREDENTIALS = [
  { role: 'Admin', email: 'admin@silverbirch.co.ke', password: 'Admin@2026', roleKey: 'admin' as const },
  { role: 'Finance', email: 'finance@silverbirch.co.ke', password: 'Finance@2026', roleKey: 'finance' as const },
  { role: 'Board Member', email: 'board@silverbirch.co.ke', password: 'Board@2026', roleKey: 'board' as const },
  { role: 'Security', email: 'security@silverbirch.co.ke', password: 'Security@2026', roleKey: 'security' as const },
  { role: 'Member', email: 'member@silverbirch.co.ke', password: 'Member@2026', roleKey: 'member' as const },
];

// ─── Units / Plots ────────────────────────────────────────────────────────────

export const MOCK_UNITS: Unit[] = [
  {
    id: 'unit-001', unitNumber: 'A101', block: 'Block A', type: 'apartment',
    sizeSqm: 72, bedrooms: 2, bathrooms: 1, parkingBays: 1,
    status: 'occupied', monthlyLevy: 28500,
    tenantId: 'tenant-001', tenantName: 'John Kamau', tenantEmail: 'john.kamau@gmail.com', tenantPhone: '+254 712 345 678',
    leaseStart: '2024-03-01', leaseEnd: '2026-02-28', leaseStatus: 'active',
    arrearsBalance: 0, lastPaymentDate: '2026-07-01', lastPaymentAmount: 28500,
  },
  {
    id: 'unit-002', unitNumber: 'A102', block: 'Block A', type: 'apartment',
    sizeSqm: 68, bedrooms: 2, bathrooms: 1, parkingBays: 1,
    status: 'occupied', monthlyLevy: 27500,
    tenantId: 'tenant-002', tenantName: 'Grace Wanjiku', tenantEmail: 'grace.wanjiku@outlook.com', tenantPhone: '+254 722 456 789',
    leaseStart: '2023-08-01', leaseEnd: '2026-07-31', leaseStatus: 'expiring',
    arrearsBalance: 27500, lastPaymentDate: '2026-06-01', lastPaymentAmount: 27500,
  },
  {
    id: 'unit-003', unitNumber: 'A201', block: 'Block A', type: 'apartment',
    sizeSqm: 85, bedrooms: 3, bathrooms: 2, parkingBays: 2,
    status: 'occupied', monthlyLevy: 34000,
    tenantId: 'tenant-003', tenantName: 'Peter Mwangi', tenantEmail: 'peter.mwangi@icloud.com', tenantPhone: '+254 733 567 890',
    leaseStart: '2025-01-01', leaseEnd: '2027-01-01', leaseStatus: 'active',
    arrearsBalance: 68000, lastPaymentDate: '2026-05-01', lastPaymentAmount: 34000,
  },
  {
    id: 'unit-004', unitNumber: 'B101', block: 'Block B', type: 'townhouse',
    sizeSqm: 120, bedrooms: 3, bathrooms: 2, parkingBays: 2,
    status: 'occupied', monthlyLevy: 42000,
    tenantId: 'tenant-004', tenantName: 'Amina Hassan', tenantEmail: 'amina.hassan@gmail.com', tenantPhone: '+254 744 678 901',
    leaseStart: '2024-06-01', leaseEnd: '2026-05-31', leaseStatus: 'expired',
    arrearsBalance: 126000, lastPaymentDate: '2026-03-01', lastPaymentAmount: 42000,
  },
  {
    id: 'unit-005', unitNumber: 'B102', block: 'Block B', type: 'townhouse',
    sizeSqm: 118, bedrooms: 3, bathrooms: 2, parkingBays: 2,
    status: 'vacant', monthlyLevy: 41000,
    arrearsBalance: 0,
  },
  {
    id: 'unit-006', unitNumber: 'B201', block: 'Block B', type: 'apartment',
    sizeSqm: 78, bedrooms: 2, bathrooms: 2, parkingBays: 1,
    status: 'occupied', monthlyLevy: 31000,
    tenantId: 'tenant-005', tenantName: 'David Ochieng', tenantEmail: 'david.ochieng@gmail.com', tenantPhone: '+254 755 789 012',
    leaseStart: '2025-03-01', leaseEnd: '2027-02-28', leaseStatus: 'active',
    arrearsBalance: 0, lastPaymentDate: '2026-07-02', lastPaymentAmount: 31000,
  },
  {
    id: 'unit-007', unitNumber: 'C101', block: 'Block C', type: 'penthouse',
    sizeSqm: 210, bedrooms: 4, bathrooms: 3, parkingBays: 3,
    status: 'occupied', monthlyLevy: 85000,
    tenantId: 'tenant-006', tenantName: 'Priya Patel', tenantEmail: 'priya.patel@corporate.co.ke', tenantPhone: '+254 766 890 123',
    leaseStart: '2024-01-01', leaseEnd: '2027-01-01', leaseStatus: 'active',
    arrearsBalance: 0, lastPaymentDate: '2026-07-01', lastPaymentAmount: 85000,
  },
  {
    id: 'unit-008', unitNumber: 'C102', block: 'Block C', type: 'studio',
    sizeSqm: 42, bedrooms: 1, bathrooms: 1, parkingBays: 1,
    status: 'notice_given', monthlyLevy: 19500,
    tenantId: 'tenant-007', tenantName: 'Faith Njeri', tenantEmail: 'faith.njeri@gmail.com', tenantPhone: '+254 777 901 234',
    leaseStart: '2025-06-01', leaseEnd: '2026-08-31', leaseStatus: 'expiring',
    arrearsBalance: 19500, lastPaymentDate: '2026-06-01', lastPaymentAmount: 19500,
  },
  {
    id: 'unit-009', unitNumber: 'C201', block: 'Block C', type: 'apartment',
    sizeSqm: 76, bedrooms: 2, bathrooms: 1, parkingBays: 1,
    status: 'occupied', monthlyLevy: 30500,
    tenantId: 'tenant-008', tenantName: 'Samuel Otieno', tenantEmail: 's.otieno@safaricom.co.ke', tenantPhone: '+254 788 012 345',
    leaseStart: '2023-11-01', leaseEnd: '2025-10-31', leaseStatus: 'expired',
    arrearsBalance: 91500, lastPaymentDate: '2026-04-01', lastPaymentAmount: 30500,
  },
  {
    id: 'unit-010', unitNumber: 'D101', block: 'Block D', type: 'townhouse',
    sizeSqm: 135, bedrooms: 3, bathrooms: 2, parkingBays: 2,
    status: 'occupied', monthlyLevy: 46000,
    tenantId: 'tenant-009', tenantName: 'Fatuma Ali', tenantEmail: 'fatuma.ali@mweb.co.ke', tenantPhone: '+254 799 123 456',
    leaseStart: '2024-09-01', leaseEnd: '2026-08-31', leaseStatus: 'active',
    arrearsBalance: 0, lastPaymentDate: '2026-07-03', lastPaymentAmount: 46000,
  },
  {
    id: 'unit-011', unitNumber: 'D102', block: 'Block D', type: 'apartment',
    sizeSqm: 65, bedrooms: 2, bathrooms: 1, parkingBays: 1,
    status: 'maintenance', monthlyLevy: 26000,
    arrearsBalance: 0,
  },
  {
    id: 'unit-012', unitNumber: 'D201', block: 'Block D', type: 'apartment',
    sizeSqm: 80, bedrooms: 2, bathrooms: 2, parkingBays: 1,
    status: 'occupied', monthlyLevy: 32000,
    tenantId: 'tenant-010', tenantName: 'Rahel Tesfaye', tenantEmail: 'rahel.t@gmail.com', tenantPhone: '+254 700 234 567',
    leaseStart: '2025-05-01', leaseEnd: '2027-04-30', leaseStatus: 'active',
    arrearsBalance: 0, lastPaymentDate: '2026-07-01', lastPaymentAmount: 32000,
  },
];

// ─── Work Orders ──────────────────────────────────────────────────────────────

export const MOCK_WORK_ORDERS: WorkOrder[] = [
  {
    id: 'wo-001', woNumber: 'WO-2026-0047', unitId: 'unit-003', unitNumber: 'A201',
    category: 'Plumbing', description: 'Burst geyser — water leaking into ceiling of unit below',
    priority: 'critical', status: 'in_progress',
    assignedTo: 'Benson Mutua', contractorCompany: 'AquaFix Plumbing Nairobi',
    createdDate: '2026-07-17', targetDate: '2026-07-18',
    estimatedCost: 45000, actualCost: 38000,
    reportedBy: 'Peter Mwangi', notes: 'Geyser unit ordered, installation scheduled 18 Jul',
  },
  {
    id: 'wo-002', woNumber: 'WO-2026-0046', unitId: 'unit-007', unitNumber: 'C101',
    category: 'Electrical', description: 'Main DB board tripping — intermittent power loss',
    priority: 'high', status: 'assigned',
    assignedTo: 'James Kariuki', contractorCompany: 'Volt Masters Electrical',
    createdDate: '2026-07-16', targetDate: '2026-07-19',
    estimatedCost: 22000,
    reportedBy: 'Priya Patel',
  },
  {
    id: 'wo-003', woNumber: 'WO-2026-0045', unitId: 'unit-001', unitNumber: 'A101',
    category: 'General Maintenance', description: 'Broken gate motor — main entrance',
    priority: 'high', status: 'pending_approval',
    assignedTo: 'SecureGate Solutions', contractorCompany: 'SecureGate Solutions Ltd',
    createdDate: '2026-07-14', targetDate: '2026-07-17',
    estimatedCost: 68000, actualCost: 68000,
    reportedBy: 'Security Staff', notes: 'Awaiting board approval for spend > KES 50,000',
  },
  {
    id: 'wo-004', woNumber: 'WO-2026-0044', unitId: 'unit-008', unitNumber: 'C102',
    category: 'Painting', description: 'Interior repaint required — walls damaged by previous tenant',
    priority: 'medium', status: 'new',
    createdDate: '2026-07-15', targetDate: '2026-07-25',
    estimatedCost: 32000,
    reportedBy: 'Faith Njeri',
  },
  {
    id: 'wo-005', woNumber: 'WO-2026-0043', unitId: 'unit-006', unitNumber: 'B201',
    category: 'Landscaping', description: 'Garden irrigation system broken — section 2 beds',
    priority: 'low', status: 'assigned',
    assignedTo: 'Vusi Khumalo', contractorCompany: 'GreenThumb Landscapes Nairobi',
    createdDate: '2026-07-13', targetDate: '2026-07-22',
    estimatedCost: 18000,
    reportedBy: 'Estate Manager',
  },
  {
    id: 'wo-006', woNumber: 'WO-2026-0042', unitId: 'unit-004', unitNumber: 'B101',
    category: 'Plumbing', description: 'Blocked drain in kitchen — water backing up',
    priority: 'medium', status: 'closed',
    assignedTo: 'Benson Mutua', contractorCompany: 'AquaFix Plumbing Nairobi',
    createdDate: '2026-07-10', targetDate: '2026-07-12', closedDate: '2026-07-11',
    estimatedCost: 8500, actualCost: 7500,
    reportedBy: 'Amina Hassan',
  },
];

// ─── Transactions ─────────────────────────────────────────────────────────────

export const MOCK_TRANSACTIONS: Transaction[] = [
  { id: 'txn-001', date: '2026-07-01', unitId: 'unit-001', unitNumber: 'A101', tenantName: 'John Kamau', type: 'payment', description: 'July 2026 Contribution — M-Pesa', amount: 28500, balance: 0, status: 'paid', reference: 'MPESA-20260701-0012', processedBy: 'M-Pesa' },
  { id: 'txn-002', date: '2026-07-01', unitId: 'unit-002', unitNumber: 'A102', tenantName: 'Grace Wanjiku', type: 'levy', description: 'July 2026 Contribution Due', amount: 27500, balance: 27500, status: 'overdue', reference: 'CONT-2026-07-A102' },
  { id: 'txn-003', date: '2026-07-01', unitId: 'unit-003', unitNumber: 'A201', tenantName: 'Peter Mwangi', type: 'levy', description: 'July 2026 Contribution Due', amount: 34000, balance: 68000, status: 'overdue', reference: 'CONT-2026-07-A201' },
  { id: 'txn-004', date: '2026-07-01', unitId: 'unit-004', unitNumber: 'B101', tenantName: 'Amina Hassan', type: 'levy', description: 'July 2026 Contribution Due', amount: 42000, balance: 126000, status: 'overdue', reference: 'CONT-2026-07-B101' },
  { id: 'txn-005', date: '2026-07-02', unitId: 'unit-006', unitNumber: 'B201', tenantName: 'David Ochieng', type: 'payment', description: 'July 2026 Contribution — Bank Transfer', amount: 31000, balance: 0, status: 'paid', reference: 'EFT-20260702-0031', processedBy: 'Bank' },
  { id: 'txn-006', date: '2026-07-01', unitId: 'unit-007', unitNumber: 'C101', tenantName: 'Priya Patel', type: 'payment', description: 'July 2026 Contribution — Bank Transfer', amount: 85000, balance: 0, status: 'paid', reference: 'EFT-20260701-0009', processedBy: 'Bank' },
  { id: 'txn-007', date: '2026-07-03', unitId: 'unit-010', unitNumber: 'D101', tenantName: 'Fatuma Ali', type: 'payment', description: 'July 2026 Contribution — M-Pesa', amount: 46000, balance: 0, status: 'paid', reference: 'MPESA-20260703-0044', processedBy: 'M-Pesa' },
  { id: 'txn-008', date: '2026-07-15', unitId: 'unit-003', unitNumber: 'A201', tenantName: 'Peter Mwangi', type: 'penalty', description: 'Late payment penalty — June arrears', amount: 2850, balance: 70850, status: 'pending', reference: 'PEN-2026-07-0003' },
  { id: 'txn-009', date: '2026-07-10', unitId: 'unit-000', unitNumber: 'Common', tenantName: 'Estate Account', type: 'expense', description: 'AquaFix Plumbing — WO-2026-0042', amount: -7500, balance: 0, status: 'paid', reference: 'EXP-20260710-001', processedBy: 'Finance' },
];

// ─── Notices ──────────────────────────────────────────────────────────────────

export const MOCK_NOTICES: Notice[] = [
  { id: 'notice-001', title: 'Scheduled Water Interruption — 22 July 2026', body: 'Municipal supply will be interrupted on Tuesday 22 July between 08:00 and 16:00 for maintenance. Please store sufficient water.', category: 'Utilities', publishedDate: '2026-07-18', expiryDate: '2026-07-23', priority: 'urgent', publishedBy: 'Estate Manager' },
  { id: 'notice-002', title: 'AGM Notice — 5 August 2026 at 18:30', body: 'The Annual General Meeting of SilverBirch Estate will be held on Wednesday 5 August 2026 at 18:30 in the Function Room.', category: 'Governance', publishedDate: '2026-07-15', expiryDate: '2026-08-06', priority: 'normal', publishedBy: 'Board Secretary' },
  { id: 'notice-003', title: 'Pool Closure — Maintenance 20–21 July', body: 'The communal pool will be closed for chemical balancing and pump maintenance on Monday 20 and Tuesday 21 July.', category: 'Amenities', publishedDate: '2026-07-17', expiryDate: '2026-07-22', priority: 'info', publishedBy: 'Estate Manager' },
];

// ─── Chart Data ───────────────────────────────────────────────────────────────

export const LEVY_COLLECTION_TREND = [
  { week: 'W1 May', billed: 384500, collected: 362000, rate: 94.2 },
  { week: 'W2 May', billed: 384500, collected: 351000, rate: 91.3 },
  { week: 'W3 May', billed: 384500, collected: 378000, rate: 98.3 },
  { week: 'W4 May', billed: 384500, collected: 345000, rate: 89.7 },
  { week: 'W1 Jun', billed: 384500, collected: 369000, rate: 96.0 },
  { week: 'W2 Jun', billed: 384500, collected: 332000, rate: 86.4 },
  { week: 'W3 Jun', billed: 384500, collected: 356000, rate: 92.6 },
  { week: 'W4 Jun', billed: 384500, collected: 371000, rate: 96.5 },
  { week: 'W1 Jul', billed: 398000, collected: 312000, rate: 78.4 },
  { week: 'W2 Jul', billed: 398000, collected: 289000, rate: 72.6 },
];

export const MONTHLY_REVENUE_EXPENSES = [
  { month: 'Feb', revenue: 352000, expenses: 184000 },
  { month: 'Mar', revenue: 378000, expenses: 221000 },
  { month: 'Apr', revenue: 361000, expenses: 198000 },
  { month: 'May', revenue: 382000, expenses: 246000 },
  { month: 'Jun', revenue: 358000, expenses: 213000 },
  { month: 'Jul', revenue: 289000, expenses: 162000 },
];