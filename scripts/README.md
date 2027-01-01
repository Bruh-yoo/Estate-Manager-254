# Repository scripts

Tracked root scripts:

- `setup.sh` — setup helper; inspect its actions and prerequisites before use.
- `migrate_chroma_to_weaviate.py` — migration utility; do not run without
  explicit approval, a defined source/target, and a verified recovery plan.

Backend provisioning, seed, import, and password-policy scripts live under
`backend/scripts/`. They may change database state. Do not run them for routine
setup; SilverBirch provisioning and imports remain on hold pending explicit
owner approval, verified test isolation, and backup/restore gates.

This README describes file locations only; no script was executed or validated
as part of the documentation update.
