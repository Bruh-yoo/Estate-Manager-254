/**
 * Finance API — GL summary, transactions, and levy metrics
 */

import { apiClient } from './client';
import { contributionsApi } from './contributions';
import { paymentsApi } from './payments';
import type { ContributionResponse, PaymentResponse } from '@/types';
import type { Transaction, TransactionType } from '@/types';

export interface AccountSummary {
  account_id: number;
  account_code: string;
  account_name: string;
  account_type: string;
  opening_balance: number;
  total_debits: number;
  total_credits: number;
  closing_balance: number;
  transaction_count: number;
}

export interface FinancialSummary {
  as_of_date: string;
  assets_total: number;
  liabilities_total: number;
  equity_total: number;
  revenue_total: number;
  expense_total: number;
  net_income: number;
  accounts: AccountSummary[];
}

export interface FinanceTransaction {
  id: number;
  gl_account_id: number;
  transaction_date: string;
  amount: number;
  transaction_type: string;
  description: string;
  reference?: string | null;
  source?: string | null;
  is_reconciled: boolean;
}

export interface ArrearsBucket {
  id: string;
  label: string;
  amount: number;
  units: number;
  badgeVariant: 'warning' | 'destructive';
}

export interface MonthlyRevenueExpense {
  month: string;
  revenue: number;
  expenses: number;
}

export interface LevyTrendPoint {
  week: string;
  billed: number;
  collected: number;
  rate: number;
}

export interface LevyMetrics {
  totalBilled: number;
  totalCollected: number;
  totalArrears: number;
  collectionRate: number;
  overduePlotCount: number;
  expensesMtd: number;
  revenueMtd: number;
  netIncome: number;
  arrearsAging: ArrearsBucket[];
  monthlyRevenueExpenses: MonthlyRevenueExpense[];
  levyTrend: LevyTrendPoint[];
  transactions: Transaction[];
  summary: FinancialSummary | null;
  usingFallback: boolean;
}

function num(value: unknown): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function formatMonthKey(dateStr: string): string {
  const d = new Date(dateStr);
  return d.toLocaleDateString('en-KE', { month: 'short' });
}

function outstanding(contribution: ContributionResponse): number {
  return Math.max(0, num(contribution.amount_due) - num(contribution.amount_paid));
}

function daysSince(dateStr: string): number {
  const due = new Date(dateStr);
  const now = new Date();
  due.setHours(0, 0, 0, 0);
  now.setHours(0, 0, 0, 0);
  return Math.floor((now.getTime() - due.getTime()) / (1000 * 60 * 60 * 24));
}

function mapContributionToTransaction(c: ContributionResponse): Transaction {
  const balance = outstanding(c);
  let type: TransactionType = 'levy';
  if (c.status === 'overdue') type = 'penalty';
  if (num(c.penalty_applied) > 0 && c.status !== 'paid') type = 'penalty';

  return {
    id: `cont-${c.id}`,
    date: c.due_date,
    unitId: String(c.plot_id),
    unitNumber: `Plot ${c.plot_id}`,
    tenantName: c.member_id.slice(0, 8),
    type,
    description: c.reference_number ?? `Contribution #${c.id}`,
    amount: num(c.amount_due),
    balance,
    status: c.status,
    reference: c.reference_number ?? `CONT-${c.id}`,
  };
}

function mapPaymentToTransaction(p: PaymentResponse): Transaction {
  return {
    id: `pay-${p.id}`,
    date: p.payment_date,
    unitId: p.member_id,
    unitNumber: '—',
    tenantName: p.member_id.slice(0, 8),
    type: 'payment',
    description: `${p.payment_method.toUpperCase()} payment`,
    amount: num(p.amount),
    balance: 0,
    status: p.status,
    reference: p.reference ?? `PAY-${p.id}`,
  };
}

function buildArrearsAging(contributions: ContributionResponse[]): ArrearsBucket[] {
  const overdue = contributions.filter(c => c.status === 'overdue' || outstanding(c) > 0);
  const buckets = {
    current: { amount: 0, plots: new Set<number>() },
    mid: { amount: 0, plots: new Set<number>() },
    old: { amount: 0, plots: new Set<number>() },
  };

  for (const c of overdue) {
    const amt = outstanding(c) + num(c.penalty_applied);
    const days = daysSince(c.due_date);
    if (days <= 30) {
      buckets.current.amount += amt;
      buckets.current.plots.add(c.plot_id);
    } else if (days <= 60) {
      buckets.mid.amount += amt;
      buckets.mid.plots.add(c.plot_id);
    } else {
      buckets.old.amount += amt;
      buckets.old.plots.add(c.plot_id);
    }
  }

  return [
    {
      id: 'age-30',
      label: '0–30 Days',
      amount: buckets.current.amount,
      units: buckets.current.plots.size,
      badgeVariant: 'warning',
    },
    {
      id: 'age-60',
      label: '31–60 Days',
      amount: buckets.mid.amount,
      units: buckets.mid.plots.size,
      badgeVariant: 'warning',
    },
    {
      id: 'age-90',
      label: '60+ Days',
      amount: buckets.old.amount,
      units: buckets.old.plots.size,
      badgeVariant: 'destructive',
    },
  ];
}

function buildMonthlyRevenueExpenses(
  contributions: ContributionResponse[],
  payments: PaymentResponse[],
  summary: FinancialSummary | null
): MonthlyRevenueExpense[] {
  const byMonth = new Map<string, { revenue: number; expenses: number }>();

  for (const p of payments) {
    const key = formatMonthKey(p.payment_date);
    const row = byMonth.get(key) ?? { revenue: 0, expenses: 0 };
    row.revenue += num(p.amount);
    byMonth.set(key, row);
  }

  for (const c of contributions) {
    if (c.status === 'paid') continue;
    const key = formatMonthKey(c.due_date);
    const row = byMonth.get(key) ?? { revenue: 0, expenses: 0 };
    row.expenses += num(c.penalty_applied);
    byMonth.set(key, row);
  }

  if (byMonth.size === 0 && summary) {
    const month = formatMonthKey(summary.as_of_date);
    byMonth.set(month, {
      revenue: num(summary.revenue_total),
      expenses: num(summary.expense_total),
    });
  }

  const months = Array.from(byMonth.entries())
    .slice(-6)
    .map(([month, values]) => ({ month, ...values }));

  return months.length
    ? months
    : [
        {
          month: 'Current',
          revenue: num(summary?.revenue_total),
          expenses: num(summary?.expense_total),
        },
      ];
}

function buildLevyTrend(
  contributions: ContributionResponse[],
  payments: PaymentResponse[]
): LevyTrendPoint[] {
  const byMonth = new Map<string, { billed: number; collected: number }>();

  for (const c of contributions) {
    const key = formatMonthKey(c.due_date);
    const row = byMonth.get(key) ?? { billed: 0, collected: 0 };
    row.billed += num(c.amount_due);
    row.collected += num(c.amount_paid);
    byMonth.set(key, row);
  }

  for (const p of payments) {
    const key = formatMonthKey(p.payment_date);
    const row = byMonth.get(key) ?? { billed: 0, collected: 0 };
    row.collected += num(p.amount);
    byMonth.set(key, row);
  }

  return Array.from(byMonth.entries())
    .slice(-6)
    .map(([week, values]) => ({
      week,
      billed: values.billed,
      collected: values.collected,
      rate: values.billed > 0 ? Math.round((values.collected / values.billed) * 1000) / 10 : 0,
    }));
}

export const financeApi = {
  getSummary(asOfDate?: string): Promise<FinancialSummary> {
    const date = asOfDate ?? new Date().toISOString().slice(0, 10);
    return apiClient.get<FinancialSummary>('/finance/summary', {
      params: { as_of_date: date },
    });
  },

  listTransactions(params?: {
    skip?: number;
    limit?: number;
    start_date?: string;
    end_date?: string;
  }) {
    return apiClient.get<{ items: FinanceTransaction[]; total: number }>('/finance/transactions', {
      params: {
        skip: params?.skip ?? 0,
        limit: params?.limit ?? 100,
        ...(params?.start_date ? { start_date: params.start_date } : {}),
        ...(params?.end_date ? { end_date: params.end_date } : {}),
      },
    });
  },

  async getLevyMetrics(asOfDate?: string): Promise<LevyMetrics> {
    const date = asOfDate ?? new Date().toISOString().slice(0, 10);
    let summary: FinancialSummary | null = null;
    let usingFallback = false;

    try {
      summary = await this.getSummary(date);
    } catch {
      usingFallback = true;
    }

    let contributions: ContributionResponse[] = [];
    let payments: PaymentResponse[] = [];

    try {
      [contributions, payments] = await Promise.all([
        contributionsApi.list(0, 1000),
        paymentsApi.list(0, 1000),
      ]);
    } catch (error) {
      throw error instanceof Error
        ? new Error(`Unable to load financial records: ${error.message}`)
        : new Error('Unable to load financial records.');
    }

    const totalBilled = contributions.reduce((sum, c) => sum + num(c.amount_due), 0);
    const totalCollectedFromContributions = contributions.reduce(
      (sum, c) => sum + num(c.amount_paid),
      0
    );
    const totalCollectedFromPayments = payments.reduce((sum, p) => sum + num(p.amount), 0);
    const totalCollected = Math.max(totalCollectedFromContributions, totalCollectedFromPayments);
    const totalArrears = contributions.reduce(
      (sum, c) => sum + outstanding(c) + (c.status === 'overdue' ? num(c.penalty_applied) : 0),
      0
    );
    const collectionRate = totalBilled > 0 ? (totalCollected / totalBilled) * 100 : 0;
    const overduePlotCount = new Set(
      contributions.filter(c => c.status === 'overdue' || outstanding(c) > 0).map(c => c.plot_id)
    ).size;

    const revenueMtd = summary ? num(summary.revenue_total) : totalCollected;
    const expensesMtd = summary
      ? num(summary.expense_total)
      : contributions.reduce((sum, c) => sum + num(c.penalty_applied), 0);
    const netIncome = summary ? num(summary.net_income) : revenueMtd - expensesMtd;

    const transactions = [
      ...contributions.map(mapContributionToTransaction),
      ...payments.map(mapPaymentToTransaction),
    ].sort((a, b) => b.date.localeCompare(a.date));

    return {
      totalBilled,
      totalCollected,
      totalArrears,
      collectionRate,
      overduePlotCount,
      expensesMtd,
      revenueMtd,
      netIncome,
      arrearsAging: buildArrearsAging(contributions),
      monthlyRevenueExpenses: buildMonthlyRevenueExpenses(contributions, payments, summary),
      levyTrend: buildLevyTrend(contributions, payments),
      transactions,
      summary,
      usingFallback: usingFallback && !contributions.length && !payments.length,
    };
  },
};

export default financeApi;
