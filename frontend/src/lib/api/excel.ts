/**
 * Excel import API — validate, preview, and import spreadsheets
 */

import { tokenStorage } from './client';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const FULL_API_URL = `${API_BASE_URL}/api/v1`;

export interface ExcelValidateResult {
  valid: boolean;
  file_type?: 'xlsx' | 'xls' | 'csv';
  sheet_names: string[];
  file_size?: number;
  issues?: Array<{
    severity: 'error' | 'warning';
    message: string;
    sheet?: string | null;
    row?: number | null;
    column?: string | null;
  }>;
}

export interface TabularSheetPreview {
  name: string;
  headers: string[];
  row_count: number;
  sample_rows: string[][];
}

export interface ExcelPreviewResult {
  file_type: 'xlsx' | 'xls' | 'csv';
  filename: string;
  total_rows: number;
  sheets: TabularSheetPreview[];
  column_info: Record<string, unknown>;
}

export interface ExcelImportResult {
  status: string;
  imported_rows?: number;
  rows_processed?: number;
  skipped_rows?: number;
  import_id?: number | null;
  errors?: Array<{ sheet?: string; row?: number; message: string } | string>;
  message: string;
  plots_created?: number;
  plots_updated?: number;
  members_created?: number;
  members_updated?: number;
  contributions_created?: number;
  contributions_updated?: number;
}

export interface ExcelImportHistoryItem {
  id: number;
  original_filename: string;
  file_size?: number | null;
  sheet_count?: number | null;
  row_count?: number | null;
  status: string;
  error_message?: string | null;
  imported_at: string;
  completed_at?: string | null;
}

export interface SheetMappingPayload {
  sheet_name: string;
  target_table: string;
  field_mappings: Record<string, string>;
}

async function uploadExcel<T>(
  endpoint: string,
  file: File,
  extraFields?: Record<string, string>
): Promise<T> {
  const formData = new FormData();
  formData.append('file', file);
  if (extraFields) {
    Object.entries(extraFields).forEach(([key, value]) => {
      formData.append(key, value);
    });
  }

  const headers: HeadersInit = {};
  const token = tokenStorage.getAccess();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${FULL_API_URL}${endpoint}`, {
    method: 'POST',
    headers,
    body: formData,
  });

  const payload = await response.json();
  if (!response.ok) {
    const message =
      (typeof payload.detail === 'string' ? payload.detail : undefined) ||
      payload.message ||
      `HTTP ${response.status}`;
    throw new Error(message);
  }

  if (payload && typeof payload === 'object' && 'success' in payload && 'data' in payload) {
    return payload.data as T;
  }

  return payload as T;
}

export const excelApi = {
  validate(file: File): Promise<ExcelValidateResult> {
    return uploadExcel<ExcelValidateResult>('/excel/validate', file);
  },

  preview(file: File): Promise<ExcelPreviewResult> {
    return uploadExcel<ExcelPreviewResult>('/excel/preview', file);
  },

  importEstateWorkbook(file: File): Promise<ExcelImportResult> {
    return uploadExcel<ExcelImportResult>('/excel/import-estate-workbook', file);
  },

  listImports(limit = 50): Promise<ExcelImportHistoryItem[]> {
    const headers: HeadersInit = {};
    const token = tokenStorage.getAccess();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    return fetch(`${FULL_API_URL}/excel/imports?limit=${limit}`, { headers }).then(async response => {
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(
          (typeof payload.detail === 'string' ? payload.detail : undefined) ||
            `HTTP ${response.status}`
        );
      }
      return payload as ExcelImportHistoryItem[];
    });
  },

  import(
    file: File,
    sheetMappings: SheetMappingPayload[],
    previewOnly = false
  ): Promise<ExcelImportResult> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('sheet_mappings', JSON.stringify(sheetMappings));
    formData.append('preview_only', String(previewOnly));

    const headers: HeadersInit = {};
    const token = tokenStorage.getAccess();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    return fetch(`${FULL_API_URL}/excel/import`, {
      method: 'POST',
      headers,
      body: formData,
    }).then(async response => {
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(
          (typeof payload.detail === 'string' ? payload.detail : undefined) ||
            payload.message ||
            `HTTP ${response.status}`
        );
      }
      return payload as ExcelImportResult;
    });
  },
};

export default excelApi;
