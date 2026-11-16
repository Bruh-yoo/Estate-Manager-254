/**
 * SilverBirch Estate Manager — Typed API Types
 * Matches the backend contract defined in backend/app/schemas/
 * Version: v1 (FastAPI backend)
 */

// ─── Auth ────────────────────────────────────────────────────────────────────

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  phone?: string;
}

/** Backend LoginResponse.data shape */
export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
  expires_in: number; // seconds
  must_change_password?: boolean;
  password_change_prompt?: number;
  password_change_prompt_max?: number;
  password_change_required?: boolean;
  mfa_required?: boolean;
  mfa_token?: string;
  mfa_enrollment_required?: boolean;
}

/** Backend RegisterResponse.data shape */
export interface RegisterResponseData {
  user_id: string;
  email: string;
}

export interface RegisterResponse {
  success: boolean;
  data: RegisterResponseData;
  message: string;
}

/** JWT payload claims */
export interface JWTClaims {
  sub: string; // userId (UUID)
  exp: number;
  permissions: string[];
  /** Backend puts role names here (array). Prefer over heuristic derivation. */
  roles?: string[];
  type: 'access' | 'refresh';
  email?: string;
  first_name?: string;
  last_name?: string;
  /** Optional singular role — prefer `roles` when present. */
  role?: SilverBirchRole;
  estate_id?: number;
  estate_code?: string;
}

export interface SessionUser {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  permissions: string[];
  roles: string[];
  estate_id?: number | null;
}

export interface PasswordChangeFlags {
  must_change_password?: boolean;
  password_change_prompt?: number;
  password_change_prompt_max?: number;
  password_change_required?: boolean;
}

export interface SessionEstate {
  id: number;
  code: string;
  name: string;
  branding: {
    logo_url?: string | null;
    logo_compact_url?: string | null;
    display_name?: string | null;
    tagline?: string | null;
    colors?: Record<string, string>;
  };
}

export interface SessionResponse extends PasswordChangeFlags {
  user: SessionUser;
  estate: SessionEstate | null;
}

// ─── RBAC Roles — matches backend seeded roles ───────────────────────────────

export type SilverBirchRole = 'superadmin' | 'admin' | 'finance' | 'board' | 'security' | 'member';

/** Fallback map when JWT/session permissions are empty — mirrors backend seed. */
export const ROLE_PERMISSIONS: Record<SilverBirchRole, Record<string, string>> = {
  superadmin: { '*': 'all' },
  admin: {
    members: 'manage',
    properties: 'manage',
    contributions: 'manage',
    payments: 'manage',
    finance: 'read',
    reports: 'view',
    settings: 'edit',
    governance: 'access',
    security: 'view',
    profile: 'view',
  },
  finance: {
    finance: 'read',
    payments: 'manage',
    contributions: 'manage',
    reports: 'view',
    profile: 'view',
  },
  board: {
    governance: 'access',
    security: 'view',
    reports: 'view',
    members: 'read',
    finance: 'read',
    profile: 'view',
  },
  security: {
    cameras: 'view',
    incidents: 'manage',
    visitors: 'manage',
    security: 'view',
    profile: 'view',
  },
  member: {
    profile: 'view',
    payments: 'read',
    contributions: 'read',
    properties: 'read',
  },
};

/** Flattened permission string e.g. "payments:manage" */
export type Permission = string;

// ─── Members — matches backend/app/schemas/member.py ─────────────────────────

export type OccupancyType = 'resident' | 'non_resident' | 'vacant';

export interface MemberResponse {
  id: string; // UUID
  member_number: string;
  id_number?: string | null;
  kra_pin?: string | null;
  address?: string | null;
  status: string;
  first_name?: string;
  last_name?: string;
  email?: string;
  phone?: string;
  occupancy_type?: OccupancyType | null;
  plot_zone?: string | null;
}

export interface MemberDetailResponse extends MemberResponse {
  emergency_contact?: Record<string, string> | null;
  family_members?: unknown[] | null;
  vehicles?: unknown[] | null;
  membership_start?: string | null;
  membership_end?: string | null;
}

/** Backend MemberCreate schema (id = user UUID) */
export interface MemberCreate {
  id: string; // userId UUID
  member_number: string;
  id_number?: string | null;
  kra_pin?: string | null;
  address?: string | null;
  emergency_contact?: Record<string, string> | null;
  family_members?: unknown[] | null;
  vehicles?: unknown[] | null;
  membership_start?: string;
  status?: string;
}

// ─── Properties — matches backend/app/schemas/property.py ────────────────────

export type PlotCategory = 'residential' | 'commercial';
export type PlotType = 'detached' | 'semi-detached' | 'apartment';
export type PlotStatus = 'available' | 'occupied' | 'reserved' | 'maintenance';

export interface PlotResponse {
  id: number;
  plot_number: string;
  block?: string | null;
  size_sq_m?: number | null;
  size_sq_f?: number | null;
  category: PlotCategory;
  type?: PlotType | null;
  status: PlotStatus;
  zone_id?: number | null;
  occupancy_type?: OccupancyType | null;
  zone_code?: string | null;
}

export interface PlotDetailResponse extends PlotResponse {
  coordinates?: Record<string, number> | null;
  amenities?: string[] | null;
}

// ─── Contributions — matches backend/app/schemas/finance.py ──────────────────

export interface ContributionResponse {
  id: number;
  plan_id?: number | null;
  plot_id: number;
  member_id: string; // UUID
  due_date: string; // date string from backend
  amount_due: number;
  amount_paid: number;
  penalty_applied: number;
  carry_forward: number;
  status: string;
  reference_number?: string | null;
}

export interface ContributionPlan {
  id: number;
  name: string;
  description?: string | null;
  contribution_type: 'first' | 'second' | 'monthly';
  base_amount: number;
  discount_rate: number;
  penalty_rate: number;
  penalty_cap: number;
  is_active: boolean;
}

// ─── Payments — matches backend/app/schemas/finance.py ───────────────────────

export type PaymentMethod = 'mpesa' | 'bank' | 'cash' | 'quickbooks';
export type PaymentStatus =
  'completed' | 'pending' | 'failed' | 'reversed' | 'paid' | 'overdue' | 'partial' | 'written_off';

export interface PaymentResponse {
  id: number;
  member_id: string; // UUID
  contribution_id?: number | null;
  amount: number;
  payment_date: string; // date string from backend
  payment_method: PaymentMethod;
  reference?: string | null;
  status: PaymentStatus;
}

export interface PaymentCreate {
  member_id: string;
  contribution_id?: number | null;
  amount: number;
  payment_date: string;
  payment_method: PaymentMethod;
  reference?: string | null;
}

// ─── API Envelope (for reference) ─────────────────────────────────────────────

/** Standard response envelope */
export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message: string;
  errors?: any;
}

// ─── Legacy types (kept for existing component compatibility) ─────────────────

export type UserRole = 'estate_manager' | 'resident' | 'security' | 'maintenance' | 'board_member';

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  silverbirchRole?: SilverBirchRole;
  unitId?: string;
  avatarInitials: string;
  permissions: Permission[];
}

export type UnitStatus = 'occupied' | 'vacant' | 'notice_given' | 'maintenance';
export type UnitType = 'apartment' | 'townhouse' | 'penthouse' | 'studio';
export type LeaseStatus = 'active' | 'expiring' | 'expired' | 'terminated' | 'draft';
export type WorkOrderStatus =
  'new' | 'assigned' | 'in_progress' | 'pending_approval' | 'closed' | 'cancelled';
export type WorkOrderPriority = 'critical' | 'high' | 'medium' | 'low';
export type TransactionType = 'levy' | 'payment' | 'expense' | 'credit' | 'penalty';

export interface Unit {
  id: string;
  unitNumber: string;
  block: string;
  type: UnitType;
  sizeSqm: number;
  bedrooms: number;
  bathrooms: number;
  parkingBays: number;
  status: UnitStatus;
  monthlyLevy: number;
  tenantId?: string;
  tenantName?: string;
  tenantEmail?: string;
  tenantPhone?: string;
  leaseStart?: string;
  leaseEnd?: string;
  leaseStatus?: LeaseStatus;
  arrearsBalance: number;
  lastPaymentDate?: string;
  lastPaymentAmount?: number;
}

export interface WorkOrder {
  id: string;
  woNumber: string;
  unitId: string;
  unitNumber: string;
  category: string;
  description: string;
  priority: WorkOrderPriority;
  status: WorkOrderStatus;
  assignedTo?: string;
  contractorCompany?: string;
  createdDate: string;
  targetDate: string;
  closedDate?: string;
  estimatedCost: number;
  actualCost?: number;
  reportedBy: string;
  notes?: string;
}

export interface Transaction {
  id: string;
  date: string;
  unitId: string;
  unitNumber: string;
  tenantName: string;
  type: TransactionType;
  description: string;
  amount: number;
  balance: number;
  status: string;
  reference: string;
  processedBy?: string;
}

export interface Notice {
  id: string;
  title: string;
  body: string;
  category: string;
  publishedDate: string;
  expiryDate: string;
  priority: 'urgent' | 'normal' | 'info';
  publishedBy: string;
}

export interface NavItem {
  id: string;
  label: string;
  href: string;
  icon: string;
  badge?: number;
  roles: UserRole[];
  permission?: Permission;
}
