"""
QuickBooks OAuth2 integration for Estate Manager.

This module handles QuickBooks Online API authentication and connection
for financial data synchronization.
"""

from typing import Any, Optional

import httpx
from pydantic import BaseModel

from backend.app.core.config import settings


class QuickBooksToken(BaseModel):
    """QuickBooks OAuth2 token response."""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    realm_id: str


class QuickBooksOAuth:
    """
    QuickBooks OAuth2 client for authentication and token management.
    
    Handles:
    - OAuth2 authorization flow
    - Token exchange and refresh
    - API authentication
    - Connection state management
    """
    
    AUTH_URL = "https://app.intuit.com/connect/oauth2"
    TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v5/tokens"
    API_BASE_URL = "https://quickbooks.api.intuit.com/v3/company"
    
    def __init__(self):
        self.client_id = settings.QUICKBOOKS_CLIENT_ID
        self.client_secret = settings.QUICKBOOKS_CLIENT_SECRET
        self.redirect_uri = settings.QUICKBOOKS_REDIRECT_URI
    
    def get_authorization_url(self, state: str) -> str:
        """
        Generate the authorization URL for QuickBooks OAuth.
        
        Args:
            state: Random state string for CSRF protection
            
        Returns:
            Authorization URL to redirect user
        """
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "com.intuit.quickbooks.accounting",
            "state": state,
        }
        
        return f"{self.AUTH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
    
    async def exchange_code_for_token(self, code: str) -> QuickBooksToken:
        """
        Exchange authorization code for access token.
        
        Args:
            code: Authorization code from callback
            
        Returns:
            QuickBooksToken with access and refresh tokens
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                },
                auth=(self.client_id, self.client_secret),
                headers={"Accept": "application/json"},
            )
            
            if response.status_code != 200:
                raise ValueError(f"Token exchange failed: {response.text}")
            
            data = response.json()
            
            return QuickBooksToken(
                access_token=data["access_token"],
                refresh_token=data["refresh_token"],
                token_type=data.get("token_type", "Bearer"),
                expires_in=data["expires_in"],
                realm_id=data["realm_id"],
            )
    
    async def refresh_token(self, refresh_token: str) -> QuickBooksToken:
        """
        Refresh expired access token.
        
        Args:
            refresh_token: Current refresh token
            
        Returns:
            New QuickBooksToken
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                },
                auth=(self.client_id, self.client_secret),
                headers={"Accept": "application/json"},
            )
            
            if response.status_code != 200:
                raise ValueError(f"Token refresh failed: {response.text}")
            
            data = response.json()
            
            return QuickBooksToken(
                access_token=data["access_token"],
                refresh_token=data["refresh_token"],
                token_type=data.get("token_type", "Bearer"),
                expires_in=data["expires_in"],
                realm_id=data["realm_id"],
            )
    
    def get_api_client(self, access_token: str) -> httpx.AsyncClient:
        """
        Get authenticated API client for QuickBooks.
        
        Args:
            access_token: OAuth2 access token
            
        Returns:
            Configured httpx AsyncClient
        """
        return httpx.AsyncClient(
            base_url=self.API_BASE_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )


# Global OAuth instance
qb_oauth = QuickBooksOAuth()


__all__ = ["QuickBooksToken", "QuickBooksOAuth", "qb_oauth"]