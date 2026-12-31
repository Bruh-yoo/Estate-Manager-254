# QuickBooks integration

This package contains OAuth helper code in `oauth.py` and general-ledger
mapping code in `gl_mapping.py`. The backend exposes these routes:

| Method | Path | Current scope |
|---|---|---|
| `GET` | `/api/v1/quickbooks/auth-url` | Creates an authorization URL and server-side state |
| `POST` | `/api/v1/quickbooks/sync` | Placeholder; not a completed data sync |
| `GET` | `/api/v1/quickbooks/accounts` | Placeholder; not a completed account listing |

There is no registered callback, reconciliation endpoint, or verified
bidirectional sync in the current route module. Do not interpret placeholder
responses as evidence that data was synchronized.

The `.env.example` files list QuickBooks setting names. Keep actual values in
an approved secret store, and do not add them to command output, source, or
documentation. Provider setup and live API behavior have not been verified.
