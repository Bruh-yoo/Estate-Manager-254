'use client';
/**
 * SilverBirch Estate Manager — Excel Import Center
 * Drag-and-drop upload, sheet preview, column mapping, validation,
 * batch import for members / properties / contributions, reconciliation log.
 */
import React, { useState, useRef, useCallback, useEffect } from 'react';
import AppLayout from '@/components/AppLayout';
import PageTransition from '@/components/ui/PageTransition';
import { excelApi } from '@/lib/api/excel';
import { toast } from 'sonner';
import {
  Upload,
  FileSpreadsheet,
  ChevronRight,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  RefreshCw,
  Download,
  Eye,
  ArrowRight,
  Layers,
  Users,
  Building2,
  DollarSign,
  Clock,
  Check,
  X,
  Info,
  ChevronDown,
} from 'lucide-react';

// ─── Types ────────────────────────────────────────────────────────────────────

type ImportType = 'members' | 'properties' | 'contributions';
type WizardStep = 'upload' | 'preview' | 'mapping' | 'validate' | 'import' | 'reconcile';

interface SheetPreview {
  name: string;
  rows: string[][];
  headers: string[];
  rowCount: number;
}

interface ColumnMapping {
  sourceCol: string;
  targetField: string;
}

interface ValidationError {
  row: number;
  column: string;
  value: string;
  message: string;
  severity: 'error' | 'warning';
}

interface ReconcileEntry {
  id: string;
  timestamp: string;
  importType: ImportType;
  fileName: string;
  totalRows: number;
  imported: number;
  skipped: number;
  errors: number;
  status: 'success' | 'partial' | 'failed';
}

// ─── Mock data ────────────────────────────────────────────────────────────────

const IMPORT_FIELDS: Record<ImportType, { field: string; label: string; required: boolean }[]> = {
  members: [
    { field: 'member_number', label: 'Member Number', required: true },
    { field: 'first_name', label: 'First Name', required: true },
    { field: 'last_name', label: 'Last Name', required: true },
    { field: 'email', label: 'Email Address', required: true },
    { field: 'phone', label: 'Phone Number', required: false },
    { field: 'id_number', label: 'ID Number', required: false },
    { field: 'kra_pin', label: 'KRA PIN', required: false },
    { field: 'status', label: 'Status', required: false },
    { field: 'membership_start', label: 'Membership Start Date', required: false },
  ],
  properties: [
    { field: 'plot_number', label: 'Plot Number', required: true },
    { field: 'block', label: 'Block', required: true },
    { field: 'size_sq_m', label: 'Size (sq m)', required: false },
    { field: 'category', label: 'Category', required: true },
    { field: 'type', label: 'Type', required: false },
    { field: 'status', label: 'Status', required: false },
    { field: 'amenities', label: 'Amenities', required: false },
    { field: 'coordinates_lat', label: 'Latitude', required: false },
    { field: 'coordinates_lng', label: 'Longitude', required: false },
  ],
  contributions: [
    { field: 'member_id', label: 'Member ID', required: true },
    { field: 'plot_id', label: 'Plot ID', required: true },
    { field: 'due_date', label: 'Due Date', required: true },
    { field: 'amount_due', label: 'Amount Due', required: true },
    { field: 'amount_paid', label: 'Amount Paid', required: false },
    { field: 'payment_method', label: 'Payment Method', required: false },
    { field: 'reference_number', label: 'Reference Number', required: false },
    { field: 'status', label: 'Status', required: false },
  ],
};

const EMPTY_SHEET_PREVIEW: SheetPreview = {
  name: 'Sheet1',
  headers: [],
  rowCount: 0,
  rows: [],
};

const STEPS: { id: WizardStep; label: string }[] = [
  { id: 'upload', label: 'Upload' },
  { id: 'preview', label: 'Preview' },
  { id: 'mapping', label: 'Map Columns' },
  { id: 'validate', label: 'Validate' },
  { id: 'import', label: 'Import' },
  { id: 'reconcile', label: 'Reconcile' },
];

const IMPORT_TYPE_META: Record<
  ImportType,
  { label: string; icon: React.ElementType; color: string; bg: string }
> = {
  members: { label: 'Members', icon: Users, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  properties: {
    label: 'Properties',
    icon: Building2,
    color: 'text-green-400',
    bg: 'bg-green-500/10',
  },
  contributions: {
    label: 'Contributions',
    icon: DollarSign,
    color: 'text-amber-400',
    bg: 'bg-amber-500/10',
  },
};

// ─── Component ────────────────────────────────────────────────────────────────

export default function ExcelImportPage() {
  const [step, setStep] = useState<WizardStep>('upload');
  const [importType, setImportType] = useState<ImportType>('members');
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadedFile, setUploadedFile] = useState<{ name: string; size: number } | null>(null);
  const [sheetNames, setSheetNames] = useState<string[]>([]);
  const [sheetPreviews, setSheetPreviews] = useState<SheetPreview[]>([]);
  const [validationErrors, setValidationErrors] = useState<ValidationError[]>([]);
  const [reconcileLog, setReconcileLog] = useState<ReconcileEntry[]>([]);
  const [fileType, setFileType] = useState<'xlsx' | 'xls' | 'csv' | null>(null);
  const [validating, setValidating] = useState(false);
  const [activeSheet, setActiveSheet] = useState(0);
  const [mappings, setMappings] = useState<ColumnMapping[]>([]);
  const [isImporting, setIsImporting] = useState(false);
  const [importProgress, setImportProgress] = useState(0);
  const [importDone, setImportDone] = useState(false);
  const [importMessage, setImportMessage] = useState('');
  const [showReconcile, setShowReconcile] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const isEstateWorkbook = (name: string) =>
    /member contributions|contrib status/i.test(name);

  const refreshImportHistory = useCallback(async () => {
    try {
      const history = await excelApi.listImports(30);
      setReconcileLog(
        history.map(item => ({
          id: String(item.id),
          timestamp: new Date(item.imported_at).toLocaleString(),
          importType: 'members' as ImportType,
          fileName: item.original_filename,
          totalRows: item.row_count ?? 0,
          imported: item.row_count ?? 0,
          skipped: 0,
          errors: item.error_message ? 1 : 0,
          status:
            item.status === 'completed'
              ? 'success'
              : item.status === 'partial'
                ? 'partial'
                : 'failed',
        }))
      );
    } catch {
      /* history requires admin role — ignore for non-admin sessions */
    }
  }, []);

  useEffect(() => {
    refreshImportHistory();
  }, [refreshImportHistory]);

  const preview = sheetPreviews[activeSheet] ?? sheetPreviews[0] ?? EMPTY_SHEET_PREVIEW;
  const errorCount = validationErrors.filter(e => e.severity === 'error').length;
  const warningCount = validationErrors.filter(e => e.severity === 'warning').length;

  const processFile = useCallback(async (file: File) => {
    setSelectedFile(file);
    setUploadedFile({ name: file.name, size: file.size });
    setValidating(true);
    try {
      const result = await excelApi.validate(file);
      setSheetNames(result.sheet_names);
      setFileType(result.file_type ?? null);
      setValidationErrors(
        (result.issues ?? []).map(issue => ({
          row: issue.row ?? 0,
          column: issue.column ?? '—',
          value: '',
          message: issue.message,
          severity: issue.severity === 'error' ? 'error' : 'warning',
        }))
      );
      const issueCount = result.issues?.filter(issue => issue.severity === 'error').length ?? 0;
      if (issueCount > 0) {
        toast.warning(`Validated with ${issueCount} issue(s) — review before importing`);
      } else {
        toast.success(`File validated — ${result.sheet_names.length} sheet(s) found`);
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'File validation failed');
      setSelectedFile(null);
      setUploadedFile(null);
    } finally {
      setValidating(false);
    }
  }, []);

  const loadPreview = useCallback(async () => {
    if (!selectedFile) return;
    try {
      const result = await excelApi.preview(selectedFile);
      const previews: SheetPreview[] = result.sheets.map(sheet => ({
        name: sheet.name,
        headers: sheet.headers,
        rowCount: sheet.row_count,
        rows: sheet.sample_rows,
      }));
      setSheetPreviews(previews);
      setSheetNames(previews.map(sheet => sheet.name));
      setFileType(result.file_type);
      setActiveSheet(0);
    } catch {
      setSheetPreviews([]);
    }
  }, [selectedFile, sheetNames]);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      const file = e.dataTransfer.files[0];
      if (
        file &&
        (file.name.endsWith('.xlsx') || file.name.endsWith('.xls') || file.name.endsWith('.csv'))
      ) {
        processFile(file);
      }
    },
    [processFile]
  );

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) processFile(file);
  };

  const handleAutoMap = () => {
    const autoMapped: ColumnMapping[] = preview.headers.map(h => {
      const fields = IMPORT_FIELDS[importType];
      const match = fields.find(
        f =>
          f.label.toLowerCase().includes(h.toLowerCase()) ||
          h.toLowerCase().includes(f.field.toLowerCase().replace('_', ' '))
      );
      return { sourceCol: h, targetField: match?.field ?? '' };
    });
    setMappings(autoMapped);
  };

  const handleImport = async () => {
    if (!selectedFile) return;
    setIsImporting(true);
    setImportProgress(0);

    const interval = setInterval(() => {
      setImportProgress(p => Math.min(p + 8, 90));
    }, 120);

    try {
      const estateFile = isEstateWorkbook(selectedFile.name);
      const result = estateFile
        ? await excelApi.importEstateWorkbook(selectedFile)
        : await excelApi.import(
            selectedFile,
            mappings
              .filter(m => m.targetField)
              .map(m => ({
                sheet_name: preview.name,
                target_table: importType,
                field_mappings: { [m.sourceCol]: m.targetField },
              })),
            false
          );
      setImportMessage(result.message);
      setImportProgress(100);
      setImportDone(true);
      const importedCount = result.rows_processed ?? result.imported_rows ?? 0;
      await refreshImportHistory();
      if (!estateFile) {
        setReconcileLog(prev => [
          {
            id: `imp-${Date.now()}`,
            timestamp: new Date().toLocaleString(),
            importType,
            fileName: selectedFile.name,
            totalRows: preview.rowCount,
            imported: importedCount,
            skipped: result.skipped_rows ?? 0,
            errors: result.errors?.length ?? 0,
            status:
              result.status === 'success' || result.status === 'completed'
                ? 'success'
                : result.errors?.length
                  ? 'partial'
                  : 'failed',
          },
          ...prev,
        ]);
      }
      toast.success(result.message);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Import failed');
    } finally {
      clearInterval(interval);
      setIsImporting(false);
    }
  };

  const stepIndex = STEPS.findIndex(s => s.id === step);

  return (
    <AppLayout activeRoute="/excel-import">
      <PageTransition>
        <div className="space-y-6 fade-in">
          {/* ── Header ──────────────────────────────────────────────────── */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
                <FileSpreadsheet size={22} className="text-primary" />
                Excel Import Center
              </h1>
              <p className="text-sm text-muted-foreground mt-0.5">
                Batch import members, properties, and contributions from Excel or CSV files
              </p>
            </div>
            <button
              onClick={() => setShowReconcile(!showReconcile)}
              className="btn-secondary text-sm flex items-center gap-2"
            >
              <Clock size={14} /> Reconciliation Log
              <ChevronDown
                size={14}
                className={`transition-transform ${showReconcile ? 'rotate-180' : ''}`}
              />
            </button>
          </div>

          {/* ── Reconciliation Log (collapsible) ────────────────────────── */}
          {showReconcile && (
            <div className="card-base overflow-hidden">
              <div className="px-5 py-4 border-b border-border">
                <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                  <Clock size={14} className="text-primary" /> Import History & Reconciliation Log
                </h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border bg-muted/30">
                      {[
                        'Timestamp',
                        'Type',
                        'File',
                        'Total',
                        'Imported',
                        'Skipped',
                        'Errors',
                        'Status',
                      ].map(h => (
                        <th
                          key={h}
                          className="px-4 py-3 text-left text-xs font-semibold text-muted-foreground"
                        >
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {reconcileLog.length === 0 ? (
                      <tr>
                        <td
                          colSpan={8}
                          className="px-4 py-8 text-center text-sm text-muted-foreground"
                        >
                          No imports yet — completed imports appear here.
                        </td>
                      </tr>
                    ) : (
                      reconcileLog.map(entry => {
                        const meta = IMPORT_TYPE_META[entry.importType];
                        return (
                          <tr
                            key={entry.id}
                            className="border-b border-border/50 hover:bg-muted/20 transition-colors"
                          >
                            <td className="px-4 py-3 text-xs text-muted-foreground whitespace-nowrap">
                              {entry.timestamp}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${meta.bg} ${meta.color}`}
                              >
                                <meta.icon size={10} /> {meta.label}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-xs text-foreground max-w-[160px] truncate">
                              {entry.fileName}
                            </td>
                            <td className="px-4 py-3 text-xs font-tabular text-muted-foreground">
                              {entry.totalRows}
                            </td>
                            <td className="px-4 py-3 text-xs font-tabular text-green-400">
                              {entry.imported}
                            </td>
                            <td className="px-4 py-3 text-xs font-tabular text-amber-400">
                              {entry.skipped}
                            </td>
                            <td className="px-4 py-3 text-xs font-tabular text-red-400">
                              {entry.errors}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${
                                  entry.status === 'success'
                                    ? 'bg-green-500/10 text-green-400'
                                    : entry.status === 'partial'
                                      ? 'bg-amber-500/10 text-amber-400'
                                      : 'bg-red-500/10 text-red-400'
                                }`}
                              >
                                {entry.status === 'success' ? (
                                  <Check size={10} />
                                ) : entry.status === 'partial' ? (
                                  <AlertTriangle size={10} />
                                ) : (
                                  <X size={10} />
                                )}
                                {entry.status}
                              </span>
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ── Wizard Progress ─────────────────────────────────────────── */}
          <div className="card-base p-4">
            <div className="flex items-center gap-1 overflow-x-auto">
              {STEPS.map((s, i) => (
                <React.Fragment key={s.id}>
                  <button
                    onClick={() => i <= stepIndex && setStep(s.id)}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-all ${
                      s.id === step
                        ? 'bg-primary text-white'
                        : i < stepIndex
                          ? 'text-primary hover:bg-primary/10 cursor-pointer'
                          : 'text-muted-foreground cursor-not-allowed'
                    }`}
                  >
                    {i < stepIndex ? (
                      <Check size={11} />
                    ) : (
                      <span className="w-4 h-4 rounded-full border border-current flex items-center justify-center text-[10px]">
                        {i + 1}
                      </span>
                    )}
                    {s.label}
                  </button>
                  {i < STEPS.length - 1 && (
                    <ChevronRight size={12} className="text-muted-foreground flex-shrink-0" />
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>

          {/* ── Step: Upload ─────────────────────────────────────────────── */}
          {step === 'upload' && (
            <div className="space-y-5">
              {/* Import type selector */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {(Object.keys(IMPORT_TYPE_META) as ImportType[]).map(type => {
                  const meta = IMPORT_TYPE_META[type];
                  return (
                    <button
                      key={type}
                      onClick={() => setImportType(type)}
                      className={`card-base p-5 text-left transition-all border-2 ${
                        importType === type
                          ? 'border-primary'
                          : 'border-transparent hover:border-border'
                      }`}
                    >
                      <div
                        className={`w-10 h-10 rounded-xl flex items-center justify-center mb-3 ${meta.bg}`}
                      >
                        <meta.icon size={18} className={meta.color} />
                      </div>
                      <p className="text-sm font-semibold text-foreground">Import {meta.label}</p>
                      <p className="text-xs text-muted-foreground mt-1">
                        {type === 'members'
                          ? 'Bulk add or update member records'
                          : type === 'properties'
                            ? 'Import plot and property data'
                            : 'Upload contribution and payment records'}
                      </p>
                      {importType === type && (
                        <div className="mt-2 flex items-center gap-1 text-xs text-primary font-medium">
                          <Check size={11} /> Selected
                        </div>
                      )}
                    </button>
                  );
                })}
              </div>

              {/* Drop zone */}
              <div
                onDragOver={e => {
                  e.preventDefault();
                  setIsDragging(true);
                }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                className={`card-base p-12 text-center cursor-pointer transition-all border-2 border-dashed ${
                  isDragging
                    ? 'border-primary bg-primary/5'
                    : 'border-border hover:border-primary/50 hover:bg-muted/30'
                }`}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".xlsx,.xls,.csv"
                  className="hidden"
                  onChange={handleFileSelect}
                />
                <div
                  className={`w-16 h-16 rounded-2xl mx-auto mb-4 flex items-center justify-center transition-all ${isDragging ? 'bg-primary/20' : 'bg-muted'}`}
                >
                  <Upload
                    size={28}
                    className={isDragging ? 'text-primary' : 'text-muted-foreground'}
                  />
                </div>
                {uploadedFile ? (
                  <div>
                    <p className="text-sm font-semibold text-foreground flex items-center justify-center gap-2">
                      <FileSpreadsheet size={16} className="text-green-400" /> {uploadedFile.name}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      {(uploadedFile.size / 1024).toFixed(1)} KB
                      {fileType ? ` · ${fileType.toUpperCase()}` : ''}
                      {sheetNames.length
                        ? ` · ${sheetNames.length} sheet(s)`
                        : ' · Ready to preview'}
                    </p>
                  </div>
                ) : (
                  <div>
                    <p className="text-sm font-semibold text-foreground">
                      Drop your Excel or CSV file here
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      Supports .xlsx, .xls, .csv · Max 10 MB
                    </p>
                  </div>
                )}
              </div>

              {/* Template download */}
              <div className="card-base p-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Info size={15} className="text-primary flex-shrink-0" />
                  <p className="text-sm text-muted-foreground">
                    Download the{' '}
                    <span className="text-foreground font-medium">
                      {IMPORT_TYPE_META[importType].label}
                    </span>{' '}
                    import template to ensure correct column format.
                  </p>
                </div>
                <button className="btn-secondary text-xs flex items-center gap-1.5 flex-shrink-0">
                  <Download size={12} /> Template
                </button>
              </div>

              <div className="flex justify-end">
                <button
                  disabled={!uploadedFile || validating}
                  onClick={() => {
                    loadPreview();
                    setStep('preview');
                  }}
                  className="btn-primary flex items-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  Preview File <ArrowRight size={15} />
                </button>
              </div>
            </div>
          )}

          {/* ── Step: Preview ────────────────────────────────────────────── */}
          {step === 'preview' && (
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="flex gap-2 flex-wrap">
                  {(sheetNames.length > 0
                    ? sheetNames
                    : sheetPreviews.map(sheet => sheet.name)
                  ).map((sheet, i) => (
                    <button
                      key={sheet}
                      onClick={() => setActiveSheet(i)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                        activeSheet === i
                          ? 'bg-primary text-white'
                          : 'bg-muted text-muted-foreground hover:text-foreground'
                      }`}
                    >
                      <Layers size={11} className="inline mr-1" />
                      {sheet}
                    </button>
                  ))}
                </div>
                <span className="text-xs text-muted-foreground ml-auto">
                  {preview.rowCount} rows detected
                </span>
              </div>

              <div className="card-base overflow-hidden">
                <div className="px-5 py-3 border-b border-border flex items-center gap-2">
                  <Eye size={14} className="text-primary" />
                  <span className="text-sm font-semibold text-foreground">
                    Sheet Preview — {preview.name}
                  </span>
                  <span className="text-xs text-muted-foreground ml-auto">
                    Showing first 5 rows of {preview.rowCount}
                  </span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-border bg-primary/5">
                        <th className="px-3 py-2 text-left text-muted-foreground w-8">#</th>
                        {preview.headers.map(h => (
                          <th
                            key={h}
                            className="px-3 py-2 text-left font-semibold text-primary whitespace-nowrap"
                          >
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {preview.rows.map((row, ri) => (
                        <tr key={ri} className="border-b border-border/50 hover:bg-muted/20">
                          <td className="px-3 py-2 text-muted-foreground">{ri + 1}</td>
                          {row.map((cell, ci) => (
                            <td key={ci} className="px-3 py-2 text-foreground whitespace-nowrap">
                              {cell || <span className="text-muted-foreground italic">—</span>}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="flex justify-between">
                <button onClick={() => setStep('upload')} className="btn-secondary">
                  Back
                </button>
                <button
                  onClick={() => {
                    handleAutoMap();
                    setStep('mapping');
                  }}
                  className="btn-primary flex items-center gap-2"
                >
                  Map Columns <ArrowRight size={15} />
                </button>
              </div>
            </div>
          )}

          {/* ── Step: Column Mapping ─────────────────────────────────────── */}
          {step === 'mapping' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <p className="text-sm text-muted-foreground">
                  Map each source column to the correct {IMPORT_TYPE_META[importType].label} field
                </p>
                <button
                  onClick={handleAutoMap}
                  className="btn-secondary text-xs flex items-center gap-1.5"
                >
                  <RefreshCw size={12} /> Auto-Map
                </button>
              </div>

              <div className="card-base overflow-hidden">
                <div className="px-5 py-3 border-b border-border">
                  <div className="grid grid-cols-3 text-xs font-semibold text-muted-foreground">
                    <span>Source Column</span>
                    <span className="text-center">
                      <ArrowRight size={12} className="inline" />
                    </span>
                    <span>Target Field</span>
                  </div>
                </div>
                <div className="divide-y divide-border/50">
                  {preview.headers.map((header, i) => {
                    const mapping = mappings.find(m => m.sourceCol === header);
                    return (
                      <div key={header} className="px-5 py-3 grid grid-cols-3 items-center gap-4">
                        <div className="flex items-center gap-2">
                          <div className="w-6 h-6 rounded bg-muted flex items-center justify-center text-xs text-muted-foreground">
                            {i + 1}
                          </div>
                          <span className="text-sm font-medium text-foreground">{header}</span>
                        </div>
                        <div className="flex justify-center">
                          <ArrowRight
                            size={14}
                            className={
                              mapping?.targetField ? 'text-primary' : 'text-muted-foreground'
                            }
                          />
                        </div>
                        <select
                          value={mapping?.targetField ?? ''}
                          onChange={e => {
                            setMappings(prev => {
                              const next = prev.filter(m => m.sourceCol !== header);
                              if (e.target.value)
                                next.push({ sourceCol: header, targetField: e.target.value });
                              return next;
                            });
                          }}
                          className="w-full bg-muted border border-border rounded-lg px-3 py-1.5 text-sm text-foreground focus:outline-none focus:border-primary"
                        >
                          <option value="">— Skip this column —</option>
                          {IMPORT_FIELDS[importType].map(f => (
                            <option key={f.field} value={f.field}>
                              {f.label}
                              {f.required ? ' *' : ''}
                            </option>
                          ))}
                        </select>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Required fields check */}
              <div className="card-base p-4">
                <p className="text-xs font-semibold text-muted-foreground mb-2">Required Fields</p>
                <div className="flex flex-wrap gap-2">
                  {IMPORT_FIELDS[importType]
                    .filter(f => f.required)
                    .map(f => {
                      const mapped = mappings.some(m => m.targetField === f.field);
                      return (
                        <span
                          key={f.field}
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${
                            mapped ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'
                          }`}
                        >
                          {mapped ? <Check size={10} /> : <X size={10} />} {f.label}
                        </span>
                      );
                    })}
                </div>
              </div>

              <div className="flex justify-between">
                <button onClick={() => setStep('preview')} className="btn-secondary">
                  Back
                </button>
                <button
                  onClick={() => setStep('validate')}
                  className="btn-primary flex items-center gap-2"
                >
                  Validate Data <ArrowRight size={15} />
                </button>
              </div>
            </div>
          )}

          {/* ── Step: Validate ───────────────────────────────────────────── */}
          {step === 'validate' && (
            <div className="space-y-4">
              {/* Summary */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {[
                  {
                    label: 'Total Rows',
                    value: preview.rowCount,
                    icon: FileSpreadsheet,
                    color: 'text-foreground',
                    bg: 'bg-muted',
                  },
                  {
                    label: 'Errors',
                    value: errorCount,
                    icon: XCircle,
                    color: 'text-red-400',
                    bg: 'bg-red-500/10',
                  },
                  {
                    label: 'Warnings',
                    value: warningCount,
                    icon: AlertTriangle,
                    color: 'text-amber-400',
                    bg: 'bg-amber-500/10',
                  },
                ].map(s => (
                  <div key={s.label} className="card-base p-4 flex items-center gap-3">
                    <div
                      className={`w-10 h-10 rounded-xl flex items-center justify-center ${s.bg}`}
                    >
                      <s.icon size={18} className={s.color} />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">{s.label}</p>
                      <p className={`text-2xl font-bold ${s.color}`}>{s.value}</p>
                    </div>
                  </div>
                ))}
              </div>

              {/* Error list */}
              <div className="card-base overflow-hidden">
                <div className="px-5 py-4 border-b border-border">
                  <h3 className="text-sm font-semibold text-foreground">Validation Results</h3>
                </div>
                <div className="divide-y divide-border/50">
                  {validationErrors.map((err, i) => (
                    <div
                      key={i}
                      className={`px-5 py-3 flex items-start gap-3 ${err.severity === 'error' ? 'bg-red-500/3' : 'bg-amber-500/3'}`}
                    >
                      {err.severity === 'error' ? (
                        <XCircle size={15} className="text-red-400 flex-shrink-0 mt-0.5" />
                      ) : (
                        <AlertTriangle size={15} className="text-amber-400 flex-shrink-0 mt-0.5" />
                      )}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-xs font-semibold text-foreground">
                            Row {err.row}
                          </span>
                          <span className="text-xs text-muted-foreground">·</span>
                          <span className="text-xs font-medium text-muted-foreground">
                            {err.column}
                          </span>
                          {err.value && (
                            <span className="text-xs font-mono bg-muted px-1.5 py-0.5 rounded text-foreground">
                              {err.value}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-muted-foreground mt-0.5">{err.message}</p>
                      </div>
                      <span
                        className={`text-xs px-2 py-0.5 rounded-full font-medium flex-shrink-0 ${
                          err.severity === 'error'
                            ? 'bg-red-500/10 text-red-400'
                            : 'bg-amber-500/10 text-amber-400'
                        }`}
                      >
                        {err.severity}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {errorCount > 0 && (
                <div className="card-base p-4 border border-amber-500/20 bg-amber-500/5 flex items-start gap-3">
                  <AlertTriangle size={15} className="text-amber-400 flex-shrink-0 mt-0.5" />
                  <p className="text-xs text-muted-foreground">
                    <span className="font-semibold text-amber-300">
                      {errorCount} error{errorCount > 1 ? 's' : ''}
                    </span>{' '}
                    found. Rows with errors will be skipped during import. You can still proceed —{' '}
                    {preview.rowCount - errorCount} rows will be imported.
                  </p>
                </div>
              )}

              <div className="flex justify-between">
                <button onClick={() => setStep('mapping')} className="btn-secondary">
                  Back
                </button>
                <button
                  onClick={() => setStep('import')}
                  className="btn-primary flex items-center gap-2"
                >
                  Proceed to Import <ArrowRight size={15} />
                </button>
              </div>
            </div>
          )}

          {/* ── Step: Import ─────────────────────────────────────────────── */}
          {step === 'import' && (
            <div className="space-y-4">
              <div className="card-base p-8 text-center">
                {!isImporting && !importDone && (
                  <div className="space-y-4">
                    <div className="w-16 h-16 rounded-2xl gradient-primary flex items-center justify-center mx-auto">
                      <Upload size={28} className="text-white" />
                    </div>
                    <div>
                      <h3 className="text-lg font-bold text-foreground">Ready to Import</h3>
                      <p className="text-sm text-muted-foreground mt-1">
                        {preview.rowCount - errorCount} of {preview.rowCount} rows will be imported
                        · {errorCount} rows will be skipped
                      </p>
                    </div>
                    <div className="flex items-center justify-center gap-3 flex-wrap">
                      <div className="flex items-center gap-1.5 text-xs text-muted-foreground bg-muted px-3 py-1.5 rounded-lg">
                        <FileSpreadsheet size={12} /> {uploadedFile?.name}
                      </div>
                      <div
                        className={`flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg ${IMPORT_TYPE_META[importType].bg} ${IMPORT_TYPE_META[importType].color}`}
                      >
                        {React.createElement(IMPORT_TYPE_META[importType].icon, { size: 12 })}{' '}
                        {IMPORT_TYPE_META[importType].label}
                      </div>
                    </div>
                    <button
                      onClick={handleImport}
                      className="btn-primary mx-auto flex items-center gap-2"
                    >
                      <Upload size={15} /> Start Import
                    </button>
                  </div>
                )}

                {isImporting && (
                  <div className="space-y-4">
                    <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto animate-pulse">
                      <RefreshCw size={28} className="text-primary animate-spin" />
                    </div>
                    <h3 className="text-lg font-bold text-foreground">Importing...</h3>
                    <div className="max-w-sm mx-auto space-y-2">
                      <div className="flex justify-between text-xs text-muted-foreground">
                        <span>Processing rows</span>
                        <span>
                          {Math.round((importProgress / 100) * (preview.rowCount - errorCount))} /{' '}
                          {preview.rowCount - errorCount}
                        </span>
                      </div>
                      <div className="h-3 rounded-full bg-muted overflow-hidden">
                        <div
                          className="h-full rounded-full transition-all duration-200"
                          style={{
                            width: `${importProgress}%`,
                            background: 'var(--gradient-primary)',
                          }}
                        />
                      </div>
                      <p className="text-xs text-muted-foreground">{importProgress}% complete</p>
                    </div>
                  </div>
                )}

                {importDone && (
                  <div className="space-y-4">
                    <div className="w-16 h-16 rounded-2xl bg-green-500/10 flex items-center justify-center mx-auto">
                      <CheckCircle2 size={28} className="text-green-400" />
                    </div>
                    <h3 className="text-lg font-bold text-foreground">Import Complete!</h3>
                    <div className="grid grid-cols-3 gap-4 max-w-sm mx-auto">
                      {[
                        {
                          label: 'Imported',
                          value: preview.rowCount - errorCount,
                          color: 'text-green-400',
                        },
                        { label: 'Skipped', value: errorCount, color: 'text-amber-400' },
                        { label: 'Errors', value: 0, color: 'text-muted-foreground' },
                      ].map(s => (
                        <div key={s.label} className="bg-muted rounded-xl p-3 text-center">
                          <p className={`text-xl font-bold ${s.color}`}>{s.value}</p>
                          <p className="text-xs text-muted-foreground mt-0.5">{s.label}</p>
                        </div>
                      ))}
                    </div>
                    <button
                      onClick={() => setStep('reconcile')}
                      className="btn-primary mx-auto flex items-center gap-2"
                    >
                      View Reconciliation <ArrowRight size={15} />
                    </button>
                  </div>
                )}
              </div>

              {!isImporting && !importDone && (
                <div className="flex justify-start">
                  <button onClick={() => setStep('validate')} className="btn-secondary">
                    Back
                  </button>
                </div>
              )}
            </div>
          )}

          {/* ── Step: Reconcile ──────────────────────────────────────────── */}
          {step === 'reconcile' && (
            <div className="space-y-4">
              <div className="card-base p-6 border border-green-500/20 bg-green-500/5">
                <div className="flex items-center gap-3 mb-4">
                  <CheckCircle2 size={20} className="text-green-400" />
                  <h3 className="text-base font-semibold text-foreground">
                    Import Reconciliation Report
                  </h3>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  {[
                    { label: 'File', value: uploadedFile?.name ?? '—' },
                    { label: 'Import Type', value: IMPORT_TYPE_META[importType].label },
                    { label: 'Timestamp', value: new Date().toLocaleString('en-KE') },
                    { label: 'Status', value: 'Partial Success' },
                  ].map(d => (
                    <div key={d.label} className="bg-muted/50 rounded-xl p-3">
                      <p className="text-xs text-muted-foreground">{d.label}</p>
                      <p className="text-sm font-semibold text-foreground mt-0.5 truncate">
                        {d.value}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="card-base overflow-hidden">
                <div className="px-5 py-4 border-b border-border">
                  <h3 className="text-sm font-semibold text-foreground">
                    Row-by-Row Reconciliation
                  </h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-border bg-muted/30">
                        {['Row', 'Member No', 'Name', 'Email', 'Result', 'Note'].map(h => (
                          <th
                            key={h}
                            className="px-4 py-2 text-left font-semibold text-muted-foreground"
                          >
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {preview.rows.map((row, i) => {
                        const hasError = validationErrors.some(
                          e => e.row === i + 1 && e.severity === 'error'
                        );
                        const hasWarning = validationErrors.some(
                          e => e.row === i + 1 && e.severity === 'warning'
                        );
                        return (
                          <tr key={i} className="border-b border-border/50 hover:bg-muted/20">
                            <td className="px-4 py-2 text-muted-foreground">{i + 1}</td>
                            <td className="px-4 py-2 font-mono text-foreground">{row[0]}</td>
                            <td className="px-4 py-2 text-foreground">
                              {row[1]} {row[2]}
                            </td>
                            <td className="px-4 py-2 text-muted-foreground">{row[3]}</td>
                            <td className="px-4 py-2">
                              <span
                                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-medium ${
                                  hasError
                                    ? 'bg-red-500/10 text-red-400'
                                    : hasWarning
                                      ? 'bg-amber-500/10 text-amber-400'
                                      : 'bg-green-500/10 text-green-400'
                                }`}
                              >
                                {hasError ? (
                                  <>
                                    <X size={9} /> Skipped
                                  </>
                                ) : hasWarning ? (
                                  <>
                                    <AlertTriangle size={9} /> Imported (warn)
                                  </>
                                ) : (
                                  <>
                                    <Check size={9} /> Imported
                                  </>
                                )}
                              </span>
                            </td>
                            <td className="px-4 py-2 text-muted-foreground">
                              {validationErrors.find(e => e.row === i + 1)?.message ?? '—'}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <button
                  onClick={() => {
                    setStep('upload');
                    setUploadedFile(null);
                    setSelectedFile(null);
                    setImportDone(false);
                    setMappings([]);
                    setImportMessage('');
                    setSheetPreviews([]);
                    setValidationErrors([]);
                    setSheetNames([]);
                    setFileType(null);
                  }}
                  className="btn-secondary flex items-center gap-2"
                >
                  <RefreshCw size={14} /> New Import
                </button>
                <button className="btn-primary flex items-center gap-2">
                  <Download size={14} /> Export Report
                </button>
              </div>
            </div>
          )}
        </div>
      </PageTransition>
    </AppLayout>
  );
}
