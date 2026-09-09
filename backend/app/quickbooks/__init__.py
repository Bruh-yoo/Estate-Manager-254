"""
QuickBooks integration module for Estate Manager.
"""

# Try to import actual implementation, fall back to stub.
try:
    from .oauth import QuickBooksOAuth as _ImportedQuickBooksOAuth
    from .oauth import qb_oauth as _imported_qb_oauth
except ImportError:
    # Fallback stub for development
    class _FallbackQuickBooksOAuth:
        """QuickBooks OAuth stub for development."""

        def get_authorization_url(self, state: str) -> str:
            return f"https://quickbooks.api.intuit.com/auth?state={state}"

        async def exchange_code_for_token(self, code: str, realm_id: str) -> dict:
            return {"access_token": "stub", "realm_id": realm_id}

        async def refresh_access_token(self, refresh_token: str) -> dict:
            return {"access_token": "stub"}

    _ImportedQuickBooksOAuth = _FallbackQuickBooksOAuth  # type: ignore[misc,assignment]
    _imported_qb_oauth = _ImportedQuickBooksOAuth()

QuickBooksOAuth = _ImportedQuickBooksOAuth  # type: ignore[misc,assignment]
qb_oauth = _imported_qb_oauth  # type: ignore[misc,assignment]

__all__ = ["QuickBooksOAuth", "qb_oauth"]
