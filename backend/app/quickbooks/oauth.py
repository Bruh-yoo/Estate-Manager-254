"""
QuickBooks OAuth2 authentication.
"""

import os
from typing import Optional
import httpx
import structlog
from app.core.config import settings

logger = structlog.get_logger()


class QuickBooksOAuth:
    """QuickBooks OAuth2 implementation."""
    
    AUTH_URL = "https://appcenter.intuit.com/connect/oauth2"
    TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/tokens/token"
    API_BASE = "https://quickbooks.api.intuit.com"
    
    def __init__(
        self,
        client_id: str = settings.QUICKBOOKS_CLIENT_ID,
        client_secret: str = settings.QUICKBOOKS_CLIENT_SECRET,
        redirect_uri: str = settings.QUICKBOOKS_REDIRECT_URI,
    ):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.client = httpx.AsyncClient()
    
    def get_authorization_url(self, state: str) -> str:
        """Get OAuth authorization URL."""
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "scope": "com.intuit.quickbooks.accounting",
            "redirect_uri": self.redirect_uri,
            "state": state,
        }
        
        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self.AUTH_URL}?{query_string}"
    
    async def exchange_code_for_token(self, code: str, realm_id: str) -> dict:
        """Exchange authorization code for access token."""
        try:
            response = await self.client.post(
                self.TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                },
                auth=(self.client_id, self.client_secret),
            )
            
            if response.status_code != 200:
                logger.error("token_exchange_failed", status=response.status_code)
                raise ValueError("Failed to exchange code for token")
            
            data = response.json()
            logger.info("token_exchange_success", realm_id=realm_id)
            
            return {
                "access_token": data["access_token"],
                "refresh_token": data.get("refresh_token"),
                "expires_in": data.get("expires_in"),
                "realm_id": realm_id,
            }
        except Exception as e:
            logger.error("oauth_error", error=str(e))
            raise
    
    async def refresh_access_token(self, refresh_token: str) -> dict:
        """Refresh access token using refresh token."""
        try:
            response = await self.client.post(
                self.TOKEN_URL,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                },
                auth=(self.client_id, self.client_secret),
            )
            
            if response.status_code != 200:
                raise ValueError("Failed to refresh token")
            
            data = response.json()
            return {
                "access_token": data["access_token"],
                "expires_in": data.get("expires_in"),
            }
        except Exception as e:
            logger.error("token_refresh_error", error=str(e))
            raise
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()


# Global instance
qb_oauth = QuickBooksOAuth()


__all__ = ["QuickBooksOAuth", "qb_oauth"]