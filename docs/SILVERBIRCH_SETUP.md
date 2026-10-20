# SilverBirch Estate tenant setup

This deployment targets the **SilverBirch Estate** tenant with branding and Phase 1 rules from `SilverBirch/SilverBirch_Estate_Manager_Chat_Analysis_Report.pdf`.

## Brand assets

- Logos: `frontend/public/estates/silverbirch/` (from `SilverBirch/Silverbirch Identity_*.jpg`)
- Design tokens: `#004866` teal, `#66CB23` leaf green, `#808A96` slate, `#F4F7F8` canvas (see PDF section 9.2)

## Database

1. Run migrations (includes `010_estate_branding`):

   ```bash
   cd backend && alembic upgrade head
   ```

2. Seed the tenant and users:

   ```bash
   cd backend && python3 scripts/seed_silverbirch.py
   ```

   Override default password: `SEED_DEFAULT_PASSWORD='your-secret' python3 scripts/seed_silverbirch.py`

### Seeded accounts (estate `SILVERBIRCH`)

| Email | Role |
|-------|------|
| admin@silverbirch.estate | admin |
| finance@silverbirch.estate | finance |
| board@silverbirch.estate | board |
| security@silverbirch.estate | security |
| resident@silverbirch.estate | member |

Default password: **SilverBirch2026!** (change after first login)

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
