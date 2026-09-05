"""
Application configuration settings.

This module defines all configuration settings for the Estate Manager application
using Pydantic BaseSettings. It handles environment variables, database connections,
security settings, and external service configurations.

The settings are loaded from environment variables with sensible defaults for
development. In production, all sensitive values should be provided via
environment variables.
"""

from typing import List, Optional

from pydantic import PostgresDsn, RedisDsn, field_validator, ValidationInfo
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings class.

    This class uses Pydantic's BaseSettings to automatically load configuration
    from environment variables. All settings are typed and validated.

    Configuration is loaded from backend/.env file by default.
    """

    # =========================================================================
    # Project Information
    # =========================================================================

    PROJECT_NAME: str = "Estate Manager"
    """The name of the application, used in API documentation."""

    VERSION: str = "1.0.0"
    """Application version for API versioning and health checks."""

    API_V1_STR: str = "/api/v1"
    """Base path for all API v1 endpoints."""

    DEBUG: bool = False
    """Enable debug mode for development. Should be False in production."""

    # =========================================================================
    # Server Configuration
    # =========================================================================

    HOST: str = "localhost"
    """Server host address.

    Defaults to localhost to minimize exposure during local development.
    Containerized deployments can still override this to 0.0.0.0 when required.
    """

    PORT: int = 8000
    """Server port number."""

    # =========================================================================
    # Database Configuration
    # =========================================================================

    POSTGRES_USER: str = ""
    """PostgreSQL database username."""

    POSTGRES_PASSWORD: str = ""
    """PostgreSQL database password."""

    POSTGRES_DB: str = "estate_db"
    """PostgreSQL database name."""

    POSTGRES_HOST: str = "localhost"
    """PostgreSQL database host address."""

    POSTGRES_PORT: int = 5432
    """PostgreSQL database port number."""

    @field_validator("POSTGRES_PASSWORD", check_fields=False)
    @classmethod
    def validate_postgres_password(cls, v: str, info: ValidationInfo) -> str:
        """Require POSTGRES_PASSWORD in production."""
        if not v and info.data.get("ENVIRONMENT") == "production":
            raise ValueError("POSTGRES_PASSWORD must be set in production")
        return v

    DATABASE_URL: Optional[str] = None
    """
    Full database connection URL.

    If not provided, it will be constructed from the individual POSTGRES_* settings.
    Format: postgresql+asyncpg://user:password@host:port/db
    """

    @field_validator("DATABASE_URL", check_fields=False)
    @classmethod
    def assemble_db_connection(cls, v: Optional[str], info) -> str:
        """Assemble a database connection string, falling back to SQLite for local tests."""
        if isinstance(v, str) and v:
            if info.data.get("ENVIRONMENT") in ["staging", "production"] and "ssl=" not in v:
                separator = "&" if "?" in v else "?"
                v = f"{v}{separator}ssl=require"
            return v

        if info.data.get("ENVIRONMENT") == "test" or info.data.get("PYTEST_ALLOW_SQLITE") == "1":
            return "sqlite+aiosqlite:///:memory:"

        query = {}
        if info.data.get("ENVIRONMENT") in ["staging", "production"]:
            query["ssl"] = "require"

        return str(
            PostgresDsn.build(
                scheme="postgresql+asyncpg",
                username=info.data.get("POSTGRES_USER", "estate_user"),
                password=info.data.get("POSTGRES_PASSWORD", "estate_password"),
                host=info.data.get("POSTGRES_HOST", "localhost"),
                port=info.data.get("POSTGRES_PORT", 5432),
                path=f"/{info.data.get('POSTGRES_DB') or 'estate_db'}",
                query=query if query else None,
            )
        )

    # =========================================================================
    # Redis Configuration
    # =========================================================================

    REDIS_URL: Optional[RedisDsn] = None
    """
    Redis connection URL for caching and session storage.

    If not provided, it will be constructed from individual REDIS_* settings.
    """

    REDIS_HOST: str = "localhost"
    """Redis server host address."""

    REDIS_PORT: int = 6379
    """Redis server port number."""

    @field_validator("REDIS_URL", check_fields=False)
    @classmethod
    def assemble_redis_connection(cls, v: Optional[str], info) -> str:
        """
        Assemble Redis connection string from individual components.

        Args:
            v: The REDIS_URL value if provided
            info: Pydantic validation info containing other field values

        Returns:
            Complete Redis connection URL
        """
        if isinstance(v, str):
            return v
        return str(
            RedisDsn.build(
                scheme="redis",
                host=info.data.get("REDIS_HOST", "localhost"),
                port=info.data.get("REDIS_PORT", 6379),
            )
        )

    # =========================================================================
    # Security Configuration
    # =========================================================================

    SECRET_KEY: str = ""
    """Application secret key for general cryptographic operations."""

    JWT_SECRET_KEY: str = ""
    """Secret key for JWT token signing (fallback for HS256)."""

    @field_validator("SECRET_KEY", "JWT_SECRET_KEY", check_fields=False)
    @classmethod
    def validate_secrets(cls, v: str, info: ValidationInfo) -> str:
        """Enforce secret strength and prevent placeholders in production."""
        if info.data.get("ENVIRONMENT") not in ["staging", "production"]:
            return v

        min_length = 32
        placeholders = {"change-in-production", "changeme", "secret", "password"}

        if len(v) < min_length:
            raise ValueError(f"{info.field_name} must be at least {min_length} characters")
        if any(p in v.lower() for p in placeholders):
            raise ValueError(f"{info.field_name} looks like a placeholder value")
        return v

    JWT_PRIVATE_KEY: Optional[str] = None
    """RSA Private Key for RS256 signing."""

    JWT_PUBLIC_KEY: Optional[str] = None
    """RSA Public Key for RS256 verification."""

    @field_validator("JWT_PRIVATE_KEY", check_fields=False)
    @classmethod
    def load_private_key(cls, v: Optional[str]) -> str:
        if v: return v
        try:
            with open("certs/private_key.pem", "r") as f:
                return f.read()
        except Exception:
            return ""

    @field_validator("JWT_PUBLIC_KEY", check_fields=False)
    @classmethod
    def load_public_key(cls, v: Optional[str]) -> str:
        if v: return v
        try:
            with open("certs/public_key.pem", "r") as f:
                return f.read()
        except Exception:
            return ""

    JWT_ALGORITHM: str = "RS256"
    """Algorithm used for JWT signing. RS256 is recommended for production."""

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    """
    JWT access token expiration time in minutes.

    Access tokens are short-lived for security. After expiration,
    clients must use the refresh token to obtain a new access token.
    """

    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    """
    JWT refresh token expiration time in days.

    Refresh tokens are longer-lived and allow clients to obtain
    new access tokens without re-authenticating.
    """

    # =========================================================================
    # CORS Configuration
    # =========================================================================

    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:4028", "http://localhost:8000"]
    """
    List of allowed CORS origins.

    These are the frontend URLs that are allowed to make cross-origin
    requests to the API. In production, this should be restricted
    to your actual frontend domain.
    """

    # =========================================================================
    # Email Configuration (SMTP)
    # =========================================================================

    SMTP_HOST: str = "smtp.gmail.com"
    """SMTP server hostname for sending emails."""

    SMTP_PORT: int = 587
    """SMTP server port (587 for TLS, 465 for SSL)."""

    SMTP_USER: str = ""
    """SMTP authentication username."""

    SMTP_PASSWORD: str = ""
    """SMTP authentication password."""

    EMAIL_FROM: str = "noreply@estatemanager.co.ke"
    """Default sender email address for system emails."""

    # =========================================================================
    # M-PESA Configuration (Safaricom Mobile Payments)
    # =========================================================================

    MPESA_CONSUMER_KEY: str = ""
    """M-PESA API consumer key from Safaricom developer portal."""

    MPESA_CONSUMER_SECRET: str = ""
    """M-PESA API consumer secret from Safaricom developer portal."""

    MPESA_BUSINESS_SHORTCODE: str = ""
    """M-PESA business shortcode for payment processing."""

    MPESA_PASSKEY: str = ""
    """M-PESA passkey for STK push authentication."""

    MPESA_CALLBACK_URL: str = ""
    """URL where M-PESA will send payment callbacks."""

    MPESA_ENVIRONMENT: str = "sandbox"
    """M-PESA environment: 'sandbox' for testing, 'production' for live."""

    # =========================================================================
    # AI Configuration (OpenAI)
    # =========================================================================

    OPENAI_API_KEY: str = ""
    """OpenAI API key for AI-powered features."""

    OPENAI_MODEL: str = "gpt-4"
    """OpenAI model to use for chat completions."""

    EMBEDDING_MODEL: str = "text-embedding-ada-002"
    """OpenAI model to use for text embeddings."""

    DEFAULT_AI_PROVIDER: str = "openai"
    """Default AI provider to route requests through."""

    AI_PROVIDER_FALLBACK: str = ""
    """Optional fallback provider name for failover."""

    AI_PROVIDER_TIMEOUT: int = 30
    """Timeout for AI provider requests in seconds."""

    AI_PROVIDER_RETRIES: int = 3
    """Number of retries for transient AI provider failures."""

    # =========================================================================
    # Storage Configuration (MinIO/S3)
    # =========================================================================

    MINIO_ENDPOINT: str = "localhost:9000"
    """MinIO server endpoint for object storage."""

    MINIO_ACCESS_KEY: str = ""
    """MinIO access key for authentication."""

    MINIO_SECRET_KEY: str = ""
    """MinIO secret key for authentication."""

    MINIO_BUCKET: str = "estate-documents"
    """Default bucket name for document storage."""

    MINIO_SECURE: bool = True
    """Use HTTPS for MinIO connections. Defaults to True for security."""

    # =========================================================================
    # Monitoring Configuration
    # =========================================================================

    SENTRY_DSN: str = ""
    """Sentry DSN for error tracking and monitoring."""

    LOG_LEVEL: str = "INFO"
    """Application log level: DEBUG, INFO, WARNING, ERROR, CRITICAL."""

    # =========================================================================
    # Environment
    # =========================================================================

    ENVIRONMENT: str = "development"
    """Current environment: development, staging, production."""

    # =========================================================================
    # Twilio Configuration (SMS)
    # =========================================================================

    TWILIO_ACCOUNT_SID: str = ""
    """Twilio account SID for SMS messaging."""

    TWILIO_AUTH_TOKEN: str = ""
    """Twilio authentication token."""

    TWILIO_PHONE_NUMBER: str = ""
    """Twilio phone number for sending SMS."""

    # =========================================================================
    # WhatsApp Configuration
    # =========================================================================

    WHATSAPP_API_URL: str = ""
    """WhatsApp Business API endpoint URL."""

    WHATSAPP_TOKEN: str = ""
    """WhatsApp Business API authentication token."""

    WHATSAPP_PHONE_ID: str = ""
    """WhatsApp phone number ID."""

    # =========================================================================
    # QuickBooks Configuration
    # =========================================================================

    QUICKBOOKS_CLIENT_ID: str = ""
    """QuickBooks OAuth client ID."""

    QUICKBOOKS_CLIENT_SECRET: str = ""
    """QuickBooks OAuth client secret."""

    QUICKBOOKS_REDIRECT_URI: str = ""
    """QuickBooks OAuth redirect URI."""

    # =========================================================================
    # Cookie Configuration
    # =========================================================================

    COOKIE_SECURE: bool = True
    """Set Secure flag on auth cookies. Should be True in production (HTTPS)."""

    COOKIE_HTTPONLY: bool = True
    """Set HttpOnly flag on auth cookies to prevent JS access."""

    COOKIE_SAMESITE: str = "strict"
    """SameSite policy for auth cookies: strict, lax, or none."""

    # =========================================================================
    # Pydantic Configuration
    # =========================================================================

    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    """
    Pydantic model configuration.

    - case_sensitive: Environment variables must match field names exactly
    - env_file: Load from .env file in the backend working directory
    - extra: Ignore any extra environment variables not defined in the model
    """


# Global settings instance - use this throughout the application
settings = Settings()
