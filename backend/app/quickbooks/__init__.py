"""
QuickBooks integration module for Estate Manager.
"""

class QuickBooksOAuthStub:
    """QuickBooks OAuth stub."""
    
    def get_authorization_url(self, state):
        return f"https://quickbooks.api.intuit.com/auth?state={state}"

qb_oauth = QuickBooksOAuthStub()