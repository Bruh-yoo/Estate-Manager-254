# Excel & CSV Import Module

## Release Notes (2026-08-04)

### Verified Repository Baseline
- The Excel import workspace remains a documented repository module with parser, mapping, and API integration artifacts
- The canonical import contract is the FastAPI endpoint set for validation, preview, and import
- The current verified runtime baseline for the repo is the Next.js frontend on `http://localhost:4028` and the PostgreSQL-backed FastAPI auth path

## Overview

This module reads and accepts **Excel** (`.xlsx`, `.xls`) and **CSV** (`.csv`) uploads for estate data import. It provides a unified tabular reader, mapping engine, and FastAPI endpoints.

## Implemented Components

### 1. Tabular Reader (`excel/tabular_reader.py`)
- Unified interface for `.xlsx`, `.xls`, and `.csv`
- File type detection and size validation (50 MB default)
- Sheet extraction with headers, records, and sample rows
- CSV delimiter + encoding autodetection (`utf-8-sig`, `utf-8`, `latin-1`)

### 2. CSV Parser (`excel/csv_parser.py`)
- Sniffs delimiter (`,`, `;`, tab, `|`)
- Normalizes headers and empty rows
- Returns the same `TabularSheet` shape as Excel parsing

### 3. Workbook Parser (`excel/parser.py`)
- Parses `.xlsx` workbooks using openpyxl
- Extracts values, formulas, and previews

### 4. Sheet Mapping Engine (`excel/mapping_engine.py`)
- Member, property, payment, and maintenance default mappings
- Field transforms, defaults, and validation rules

### 5. Backend Service (`backend/app/excel/service.py`)
- Saves uploads to temp files with correct extension
- Validate / preview / import orchestration
- Applies user-provided column mappings

### 6. API Endpoints (`backend/app/api/v1/endpoints/excel.py`)
- `POST /api/v1/excel/validate` — validate Excel or CSV
- `POST /api/v1/excel/preview` — return headers + sample rows
- `POST /api/v1/excel/import` — map and accept rows for import

## Accepted File Types

| Extension | Format | Engine |
|-----------|--------|--------|
| `.xlsx` | Excel 2007+ | openpyxl |
| `.xls` | Legacy Excel | pandas (when available) |
| `.csv` | Comma/semicolon/tab separated | csv + Sniffer |

## Usage Example

```python
from excel import tabular_reader

result = tabular_reader.validate("/tmp/members.csv", "members.csv")
document = tabular_reader.read("/tmp/members.csv", "members.csv")
preview = tabular_reader.preview("/tmp/members.csv", "members.csv")
```

---

**Last Updated**: 2026-08-02