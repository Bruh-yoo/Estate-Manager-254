import { NextResponse } from 'next/server';

const MOCK_WORK_ORDERS = [
  { id: 'wo-001', woNumber: 'WO-2026-0047', unitNumber: 'A201', category: 'Plumbing', description: 'Burst geyser — water leaking into ceiling', priority: 'critical', status: 'in_progress', assignedTo: 'Benson Mutua', contractorCompany: 'AquaFix Plumbing', createdDate: '2026-07-17', targetDate: '2026-07-18', estimatedCost: 45000, reportedBy: 'Peter Mwangi' },
  { id: 'wo-002', woNumber: 'WO-2026-0046', unitNumber: 'C101', category: 'Electrical', description: 'Main DB board tripping — intermittent power loss', priority: 'high', status: 'assigned', assignedTo: 'James Kariuki', contractorCompany: 'Volt Masters Electrical', createdDate: '2026-07-16', targetDate: '2026-07-19', estimatedCost: 22000, reportedBy: 'Priya Patel' },
  { id: 'wo-003', woNumber: 'WO-2026-0045', unitNumber: 'A101', category: 'General Maintenance', description: 'Broken gate motor — main entrance', priority: 'high', status: 'pending_approval', assignedTo: 'SecureGate Solutions', contractorCompany: 'SecureGate Solutions Ltd', createdDate: '2026-07-14', targetDate: '2026-07-17', estimatedCost: 68000, reportedBy: 'Security Staff' },
  { id: 'wo-004', woNumber: 'WO-2026-0044', unitNumber: 'C102', category: 'Painting', description: 'Interior repaint required — walls damaged', priority: 'medium', status: 'new', assignedTo: null, contractorCompany: null, createdDate: '2026-07-15', targetDate: '2026-07-25', estimatedCost: 32000, reportedBy: 'Faith Njeri' },
  { id: 'wo-005', woNumber: 'WO-2026-0043', unitNumber: 'B201', category: 'Landscaping', description: 'Garden irrigation system broken', priority: 'low', status: 'assigned', assignedTo: 'Vusi Khumalo', contractorCompany: 'GreenThumb Landscapes', createdDate: '2026-07-13', targetDate: '2026-07-22', estimatedCost: 18000, reportedBy: 'Estate Manager' },
  { id: 'wo-006', woNumber: 'WO-2026-0042', unitNumber: 'B101', category: 'Plumbing', description: 'Blocked drain in kitchen', priority: 'medium', status: 'closed', assignedTo: 'Benson Mutua', contractorCompany: 'AquaFix Plumbing', createdDate: '2026-07-10', targetDate: '2026-07-12', estimatedCost: 8500, actualCost: 7500, reportedBy: 'Amina Hassan' },
  { id: 'wo-007', woNumber: 'WO-2026-0041', unitNumber: 'D101', category: 'HVAC', description: 'Air conditioning unit not cooling', priority: 'medium', status: 'new', assignedTo: null, contractorCompany: null, createdDate: '2026-07-18', targetDate: '2026-07-23', estimatedCost: 15000, reportedBy: 'Fatuma Ali' },
  { id: 'wo-008', woNumber: 'WO-2026-0040', unitNumber: 'D201', category: 'Electrical', description: 'Faulty light switches in bedroom', priority: 'low', status: 'closed', assignedTo: 'James Kariuki', contractorCompany: 'Volt Masters Electrical', createdDate: '2026-07-08', targetDate: '2026-07-10', estimatedCost: 5000, actualCost: 4500, reportedBy: 'Rahel Tesfaye' },
];

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const status = searchParams.get('status');
  const priority = searchParams.get('priority');
  const assignedTo = searchParams.get('assignedTo');

  let filtered = [...MOCK_WORK_ORDERS];
  if (status && status !== 'all') filtered = filtered.filter(w => w.status === status);
  if (priority && priority !== 'all') filtered = filtered.filter(w => w.priority === priority);
  if (assignedTo) filtered = filtered.filter(w => w.assignedTo?.toLowerCase().includes(assignedTo.toLowerCase()));

  return NextResponse.json({ success: true, data: filtered, total: filtered.length });
}

export async function POST(request: Request) {
  const body = await request.json();
  const newOrder = {
    id: `wo-${Date.now()}`,
    woNumber: `WO-2026-${String(Math.floor(Math.random() * 9000) + 1000)}`,
    createdDate: new Date().toISOString().split('T')[0],
    status: 'new',
    ...body,
  };
  return NextResponse.json({ success: true, data: newOrder }, { status: 201 });
}
