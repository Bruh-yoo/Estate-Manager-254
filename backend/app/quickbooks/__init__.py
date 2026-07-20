"""
QuickBooks integration module for Estate Manager.
"""

# Try to import actual implementation, fall back to stub
try:
    from .oauth import qb_oauth, QuickBooksOAuth
except ImportError:
    # Fallback stub for development
    class QuickBooksOAuth:
        """QuickBooks OAuth stub for development."""
        
        def get_authorization_url(self, state: str) -> str:
            return f"https://quickbooks.api.intuit.com/auth?state={state}"
        
        async def exchange_code_for_token(self, code: str, realm_id: str) -> dict:
            return {"access_token": "stub", "realm_id": realm_id}
        
        async def refresh_access_token(self, refresh_token: str) -> dict:
            return {"access_token": "stub"}
    
    qb_oauth = QuickBooksOAuth()


__all__ = ["QuickBooksOAuth", "qb_oauth"]
