# Excel and CSV handling

The repository contains tabular-reading and mapping code in this directory,
with API orchestration under `backend/app/excel/` and routes in
`backend/app/api/v1/endpoints/excel.py`.

The routes include validation, preview, import, estate-workbook import, and
import-history operations. Parsing and preview code being present does not
prove that a particular workbook is mapped correctly or that an import is safe.

## Import safety

The SilverBirch import is on hold. Do not call an import endpoint or run a
provisioning/import script until the data owner confirms mappings and
discrepancies, database testing is isolated, and a backup/restore has been
verified. No source rows should be discarded or transformed by guesswork.

For implementation details, see `tabular_reader.py`, `parser.py`,
`mapping_engine.py`, and `backend/app/excel/`. For project-wide gates, see the
[root README](../README.md).
