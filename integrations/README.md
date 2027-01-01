# Integrations

This directory currently contains no tracked provider implementation. Some
integration-related code lives elsewhere, including QuickBooks helpers under
`quickbooks/`, API routes under `backend/app/api/v1/endpoints/`, and retrieval
code under `ai/services/`.

The presence of an environment-variable example or product specification does
not mean a provider is connected or a sync is working. Check the implementation
and tests for each integration. Keep provider credentials in an approved
secret store.
