# SilverBirch Estate tenant setup

This deployment targets the **SilverBirch Estate** tenant with branding and Phase 1 rules from `SilverBirch/SilverBirch_Estate_Manager_Chat_Analysis_Report.pdf`.

## Brand assets

- Logos: `frontend/public/estates/silverbirch/` (from `SilverBirch/Silverbirch Identity_*.jpg`)
- Design tokens: `#004866` teal, `#66CB23` leaf green, `#808A96` slate, `#F4F7F8` canvas (see PDF section 9.2)

## Database

### Provisioning safety

The one-shot provision script can run migrations, seed accounts, import workbooks, and export credential material. Inspect the script and confirm the target database before running it. Its seed step requires `SEED_DEFAULT_PASSWORD`, refuses an unset/blank value, never prints the password, and does not reset passwords on existing accounts.

The generated `SilverBirch_accounts/` directory contains local credential material and must not be committed. Run provisioning only after an explicit database-target and data-preservation review. Provisioning was not run or verified in this push-preparation work.

### Step-by-step

1. Review the current Alembic head and target database. Do not run migrations on the application database as a test; trial migrations belong on an isolated disposable PostgreSQL database.
2. Check that the required roles (`admin`, `finance`, `board`, `security`, `member`) exist.
3. Confirm the local database is approved for seeding. Set `SEED_DEFAULT_PASSWORD` securely in your own PowerShell session, run `python3 scripts/seed_silverbirch.py` from `backend/`, then clear the variable. The seed refuses an unset/blank value; it sets passwords only on newly created users.

### Seeded accounts (estate `SILVERBIRCH`)

| Email | Role |
|-------|------|
| admin@silverbirch.estate | admin |
| finance@silverbirch.estate | finance |
| board@silverbirch.estate | board |
| security@silverbirch.estate | security |
| resident@silverbirch.estate | member |

The seed script requires `SEED_DEFAULT_PASSWORD`; it never prints the value and never resets existing passwords. Remove the environment variable from your shell after seeding. No seed run is claimed by this documentation update.

After login with a temporary default password, the portal prompts for a password reset (**up to 3 times**). After the 3rd prompt the change is mandatory — other API routes return 403 until `POST /auth/change-password` succeeds.

### Excel plot-owner logins

After workbook import (or `python3 scripts/backfill_excel_member_logins.py`), every active Excel owner has a portal account:

| Email pattern | Role | Password |
|---------------|------|----------|
| `plot.{plotNumber}@silverbirch.estate` | member | `EXCEL_MEMBER_DEFAULT_PASSWORD` |

Example: plot 12 → `plot.12@silverbirch.estate` (password from env / provision output).  
Vacant / unsold inventory accounts stay **inactive** (no login). Staff seed emails are never overwritten by the backfill.

### Role-based access (RBAC)

| Role | Home portal | Key capabilities |
|------|-------------|------------------|
| admin | Estate manager dashboard | Members, properties, finance read, governance, Excel, AI, communications |
| finance | Financial management | Payments, contributions, Excel import, work orders, AI, reports |
| board | Board portal | Governance, members read, finance read, reports, AI, communications |
| security | Security portal | Cameras, incidents, visitors / gate |
| member | Member portal | Own profile, payments/contributions, owned plots, visitor registration |

Enforcement: JWT `roles` + DB permissions on the API; Next.js middleware + Sidebar + `RequireRole` on the UI. Privileged role requests require both the MFA claim and server-side JTI verification. MFA token issuance changes are being tested against PostgreSQL before release; the enrollment-skip setting does not waive server-side verification.

3. Import the consolidated contributions workbook (place file under `Excel_files/`):

   ```bash
   cd backend && alembic upgrade head   # includes 012_zones_and_plot_zone
   python3 scripts/import_excel_files.py
   ```

   This loads **Consolidated Contrib Status (2)** into plots, members (`plot.*@silverbirch.estate`), and contribution balances scoped to `estate_id` for SILVERBIRCH, and stores Excel **formula text** in `excel_cells` for audit (e.g. `=C11+E11+G11` totals).

   **Occupancy (`Res?` column):** `R` → resident (lives on plot), blank → non-resident owner, `V` / unsold rows → vacant (`available` plot, no member ownership). Zones `1`–`7` are linked via `plots.zone_id`.

   UI: **Excel Import** → upload the same workbook as admin (`POST /api/v1/excel/import-estate-workbook`).

4. **Estate manager dashboard** reads live KPIs from `GET /api/v1/dashboard/kpis` (plot inventory, residency from `Res?`, members, arrears via contributions, work orders, visitors). No demo placeholder counts.

## API

- `GET /api/v1/estates/public/SILVERBIRCH` — login branding (no auth)
- `GET /api/v1/estates/me` — authenticated user's estate profile

## Finance settings (stored on estate record)

Configured in seed `settings.finance`:

- Development contribution principal KES 160,000 per tranche, penalty cap KES 48,000
- Resident service charge KES 2,500 / month; non-resident KES 1,000 / month (invoice on 1st)
- Payment reference patterns: `PLOT-{plot}-SERVICE`, `PLOT-{plot}-DEV`

**Board sign-off still required** for disputed items noted in the PDF (tranche dates, discounts, retention).

## UI

The frontend applies tokens via `EstateThemeProvider` and shows the SilverBirch logo in the sidebar and login screen.
