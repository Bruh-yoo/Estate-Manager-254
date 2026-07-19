import { NextResponse } from 'next/server';

const MOCK_VENDORS = [
  { id: 'v-001', name: 'AquaFix Plumbing Nairobi', category: 'Plumbing', contactPerson: 'Benson Mutua', phone: '+254 712 001 001', email: 'benson@aquafix.co.ke', rating: 4.8, completedJobs: 34, activeJobs: 2, status: 'active', contractExpiry: '2027-03-31', hourlyRate: 3500, registrationNo: 'NCA-PLB-2024-0112' },
  { id: 'v-002', name: 'Volt Masters Electrical', category: 'Electrical', contactPerson: 'James Kariuki', phone: '+254 722 002 002', email: 'james@voltmasters.co.ke', rating: 4.6, completedJobs: 28, activeJobs: 1, status: 'active', contractExpiry: '2026-12-31', hourlyRate: 4200, registrationNo: 'EBK-ELEC-2023-0445' },
  { id: 'v-003', name: 'SecureGate Solutions Ltd', category: 'Security Systems', contactPerson: 'Mary Njoroge', phone: '+254 733 003 003', email: 'mary@securegate.co.ke', rating: 4.3, completedJobs: 15, activeJobs: 1, status: 'active', contractExpiry: '2026-09-30', hourlyRate: 5000, registrationNo: 'PSRA-2024-0789' },
  { id: 'v-004', name: 'GreenThumb Landscapes Nairobi', category: 'Landscaping', contactPerson: 'Vusi Khumalo', phone: '+254 744 004 004', email: 'vusi@greenthumb.co.ke', rating: 4.5, completedJobs: 22, activeJobs: 1, status: 'active', contractExpiry: '2027-01-31', hourlyRate: 2800, registrationNo: 'NEMA-LAND-2023-0234' },
  { id: 'v-005', name: 'CoolBreeze HVAC Services', category: 'HVAC', contactPerson: 'Ahmed Osman', phone: '+254 755 005 005', email: 'ahmed@coolbreeze.co.ke', rating: 4.1, completedJobs: 18, activeJobs: 0, status: 'active', contractExpiry: '2026-11-30', hourlyRate: 4800, registrationNo: 'ASHRAE-KE-2024-0056' },
  { id: 'v-006', name: 'ProPaint Interiors', category: 'Painting', contactPerson: 'Lucy Wambui', phone: '+254 766 006 006', email: 'lucy@propaint.co.ke', rating: 4.7, completedJobs: 41, activeJobs: 0, status: 'active', contractExpiry: '2027-06-30', hourlyRate: 2500, registrationNo: 'NCA-PAINT-2022-0891' },
  { id: 'v-007', name: 'SwiftClean Facilities', category: 'Cleaning', contactPerson: 'Rose Achieng', phone: '+254 777 007 007', email: 'rose@swiftclean.co.ke', rating: 4.4, completedJobs: 56, activeJobs: 0, status: 'active', contractExpiry: '2026-08-31', hourlyRate: 1800, registrationNo: 'NEMA-CLN-2023-0567' },
  { id: 'v-008', name: 'BuildRight Construction', category: 'General Construction', contactPerson: 'Tom Mwenda', phone: '+254 788 008 008', email: 'tom@buildright.co.ke', rating: 3.9, completedJobs: 8, activeJobs: 0, status: 'inactive', contractExpiry: '2025-12-31', hourlyRate: 6000, registrationNo: 'NCA-CONST-2021-0334' },
];

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const category = searchParams.get('category');
  const status = searchParams.get('status');
  const search = searchParams.get('search');

  let filtered = [...MOCK_VENDORS];
  if (category && category !== 'all') filtered = filtered.filter(v => v.category === category);
  if (status && status !== 'all') filtered = filtered.filter(v => v.status === status);
  if (search) filtered = filtered.filter(v => v.name.toLowerCase().includes(search.toLowerCase()) || v.contactPerson.toLowerCase().includes(search.toLowerCase()));

  return NextResponse.json({ success: true, data: filtered, total: filtered.length });
}

export async function POST(request: Request) {
  const body = await request.json();
  const newVendor = { id: `v-${Date.now()}`, completedJobs: 0, activeJobs: 0, rating: 0, status: 'active', ...body };
  return NextResponse.json({ success: true, data: newVendor }, { status: 201 });
}
