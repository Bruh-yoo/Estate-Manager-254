"""
Application configuration settings.

This module defines all configuration settings for the Estate Manager application
using Pydantic BaseSettings. It handles environment variables, database connections,
security settings, and external service configurations.

The settings are loaded from environment variables with sensible defaults for
development. In production, all sensitive values should be provided via
environment variables.
"""

from pydantic import PostgresDsn, RedisDsn, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.db.url import ensure_async_scheme, is_supabase_url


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

    ENVIRONMENT: str = "development"
    """Current environment: development, staging, production."""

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
        """Allow empty POSTGRES_PASSWORD here; production requires DATABASE_URL or POSTGRES_PASSWORD."""
        return v

    DATABASE_URL: str | None = None
    """
    Full ordinary database connection URL for tenant-scoped application operations.
    """

    SUPERADMIN_DATABASE_URL: str | None = None
    """
    Optional separate PostgreSQL URL for explicitly authorized cross-estate operations.
    No fallback to DATABASE_URL is permitted.
    """

    DIRECT_URL: str | None = None
    """
    Optional direct or session-pooler PostgreSQL connection URL (port 5432) for Alembic
    DDL migrations when DATABASE_URL points to Supabase/PgBouncer transaction pooling (port 6543).
    """

    DB_POOL_SIZE: int | None = None
    """Optional SQLAlchemy connection pool size override (defaults to 5 for Supabase/poolers, 20 otherwise)."""

    DB_MAX_OVERFLOW: int | None = None
    """Optional SQLAlchemy max_overflow override (defaults to 10 for Supabase/poolers, 30 otherwise)."""

    DB_POOL_RECYCLE: int = 1800
    """Recycle pooled DB connections after this many seconds to avoid idle proxy drops."""

    DB_USE_NULL_POOL: bool = False
    """Disable SQLAlchemy client pooling (recommended when using external PgBouncer/serverless)."""

    DB_DISABLE_PREPARED_STATEMENTS: bool | None = None
    """Override prepared statement caching for asyncpg (auto-disabled for port 6543 or pgbouncer=true)."""

    @field_validator("DATABASE_URL", check_fields=False)
    @classmethod
    def assemble_db_connection(cls, v: str | None, info) -> str:
        """Assemble a database connection string, normalizing Postgres/Supabase schemes."""
        if isinstance(v, str) and v:
            v = ensure_async_scheme(v)
            if (
                info.data.get("ENVIRONMENT") in ["staging", "production"] or is_supabase_url(v)
            ) and ("ssl=" not in v and "sslmode=" not in v):
                separator = "&" if "?" in v else "?"
                v = f"{v}{separator}ssl=require"
            return v

        if info.data.get("ENVIRONMENT") == "test" or info.data.get("PYTEST_ALLOW_SQLITE") == "1":
            return "sqlite+aiosqlite:///:memory:"

        query_str: str | None = None
        if info.data.get("ENVIRONMENT") in ["staging", "production"]:
            query_str = "ssl=require"

        db_user = info.data.get("POSTGRES_USER") or "estate_user"
        db_password = info.data.get("POSTGRES_PASSWORD")
        if not db_password:
            if info.data.get("ENVIRONMENT") in ["staging", "production"]:
                raise ValueError(
                    "POSTGRES_PASSWORD or DATABASE_URL must be set in staging/production"
                )
            db_password = "estate_password"

        return str(
            PostgresDsn.build(
                scheme="postgresql+asyncpg",
                username=db_user,
                password=db_password,
                host=info.data.get("POSTGRES_HOST", "localhost"),
                port=info.data.get("POSTGRES_PORT", 5432),
                path=f"/{info.data.get('POSTGRES_DB') or 'estate_db'}",
                query=query_str,
            )
        )

    # =========================================================================
    # Redis Configuration
    # =========================================================================

    REDIS_URL: RedisDsn | None = None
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
    def assemble_redis_connection(cls, v: str | None, info) -> str:
        """
        Assemble Redis connection string from individual components.

        Args:
            v: The REDIS_URL value if provided
            info: Pydantic validation info containing other field values

        Returns:
            Complete Redis connection URL
        """
        if v is not None:
            return str(v)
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

    JWT_PRIVATE_KEY_FILE: str | None = None
    """Optional path to the PEM file holding the RSA private key."""

    JWT_PUBLIC_KEY_FILE: str | None = None
    """Optional path to the PEM file holding the RSA public key."""

    JWT_PRIVATE_KEY: str | None = None
    """RSA Private Key for RS256 signing (PEM content or path to PEM file)."""

    JWT_PUBLIC_KEY: str | None = None
    """RSA Public Key for RS256 verification (PEM content or path to PEM file)."""

    JWT_KEY_ID: str | None = None
    """Optional Key ID (kid) emitted in JWT headers for key rotation."""

    MFA_ENCRYPTION_KEY: str = ""
    """Dedicated secret for encrypting MFA TOTP secrets at rest (falls back to SECRET_KEY)."""

    @field_validator("JWT_PRIVATE_KEY", check_fields=False)
    @classmethod
    def load_private_key(cls, v: str | None, info: ValidationInfo) -> str:
        """Resolve the RSA private key from env content or well-known files.

        Resolution order:
        1. ``JWT_PRIVATE_KEY`` env value (PEM content, ``\\n``-escaped or real).
        2. File referenced by ``JWT_PRIVATE_KEY_FILE`` (or the value itself if a path).
        3. Well-known locations relative to CWD and to the backend directory:
           ``certs/private_key.pem``, ``jwt_private.key``.
        Returns "" when nothing is found so local/test startup can still
        import settings; RS256 signing raises a clear RuntimeError instead.
        """
        import os as _os
        from pathlib import Path as _Path

        def _normalise(pem: str) -> str:
            # CI providers often collapse newlines to literal "\n".
            if "BEGIN" in pem and "\\n" in pem and "\n" not in pem.strip():
                pem = pem.replace("\\n", "\n")
            return pem.strip() + "\n" if pem and "BEGIN" in pem else pem

        if v and "BEGIN" in v:
            return _normalise(v)
        # Value may itself be a path.
        candidates: list[str] = []
        if v and (v.endswith(".pem") or v.endswith(".key")):
            candidates.append(v)
        file_hint = ""
        try:
            file_hint = str(info.data.get("JWT_PRIVATE_KEY_FILE") or "")
        except Exception:
            file_hint = ""
        if file_hint:
            candidates.append(file_hint)
        try:
            file_hint = _os.environ.get("JWT_PRIVATE_KEY_FILE", "")
        except Exception:
            file_hint = ""
        if file_hint and file_hint not in candidates:
            candidates.append(file_hint)
        env_name = str(
            info.data.get("ENVIRONMENT") or _os.environ.get("ENVIRONMENT") or "development"
        ).lower()
        if env_name not in ("staging", "production"):
            # Well-known locations (CWD-relative first, then backend-dir-relative)
            # are checked ONLY in local development / test environments.
            here = _Path(__file__).resolve()
            backend_dir = here.parents[2]  # backend/app/core/config.py -> backend/
            candidates.extend(
                [
                    "certs/private_key.pem",
                    "backend/certs/private_key.pem",
                    "jwt_private.key",
                    "backend/jwt_private.key",
                    str(backend_dir / "certs" / "private_key.pem"),
                    str(backend_dir / "jwt_private.key"),
                ]
            )
        for cand in candidates:
            if not cand:
                continue
            try:
                p = _Path(cand)
                if p.is_file():
                    content = p.read_text(encoding="utf-8")
                    if "BEGIN" in content:
                        return _normalise(content)
            except Exception:
                continue
        return v or ""

    @field_validator("JWT_PUBLIC_KEY", check_fields=False)
    @classmethod
    def load_public_key(cls, v: str | None, info: ValidationInfo) -> str:
        """Resolve the RSA public key, deriving it from the private key if needed."""
        import os as _os
        from pathlib import Path as _Path

        def _normalise(pem: str) -> str:
            if "BEGIN" in pem and "\\n" in pem and "\n" not in pem.strip():
                pem = pem.replace("\\n", "\n")
            return pem.strip() + "\n" if pem and "BEGIN" in pem else pem

        if v and "BEGIN" in v:
            return _normalise(v)
        candidates: list[str] = []
        if v and (v.endswith(".pem") or v.endswith(".key")):
            candidates.append(v)
        for hint_key in ("JWT_PUBLIC_KEY_FILE",):
            try:
                hint = str(info.data.get(hint_key) or "")
            except Exception:
                hint = ""
            if hint:
                candidates.append(hint)
            try:
                env_hint = _os.environ.get(hint_key, "")
            except Exception:
                env_hint = ""
            if env_hint and env_hint not in candidates:
                candidates.append(env_hint)
        here = _Path(__file__).resolve()
        backend_dir = here.parents[2]
        # Derive the correct public key from the resolved private key first.
        # backend/certs/public_key.pem on this machine is stale (belongs to a
        # different keypair) so trusting it would break RS256 verification.
        try:
            priv = str(info.data.get("JWT_PRIVATE_KEY") or "")
            if "BEGIN" in priv:
                from cryptography.hazmat.primitives import serialization as _ser

                key = _ser.load_pem_private_key(priv.encode(), password=None)
                pub = key.public_key().public_bytes(
                    _ser.Encoding.PEM, _ser.PublicFormat.SubjectPublicKeyInfo
                )
                return _normalise(pub.decode())
        except Exception:
            pass
        env_name = str(
            info.data.get("ENVIRONMENT") or _os.environ.get("ENVIRONMENT") or "development"
        ).lower()
        if env_name not in ("staging", "production"):
            candidates.extend(
                [
                    "certs/public_key.pem",
                    "backend/certs/public_key.pem",
                    str(backend_dir / "certs" / "public_key.pem"),
                ]
            )
        for cand in candidates:
            if not cand:
                continue
            try:
                p = _Path(cand)
                if p.is_file():
                    content = p.read_text(encoding="utf-8")
                    if "BEGIN" in content:
                        return _normalise(content)
            except Exception:
                continue
        return v or ""

    JWT_ALGORITHM: str = "RS256"
    """Algorithm used for JWT signing. Asymmetric RS256/ES256 required."""

    @field_validator("JWT_ALGORITHM", check_fields=False)
    @classmethod
    def validate_jwt_algorithm(cls, v: str) -> str:
        """Reject symmetric or 'none' JWT algorithms to prevent key/alg confusion."""
        allowed = {"RS256", "RS384", "RS512", "ES256", "ES384", "ES512", "PS256", "PS384", "PS512"}
        if v not in allowed:
            raise ValueError(
                f"Insecure JWT_ALGORITHM '{v}'. Must be one of: {', '.join(sorted(allowed))}"
            )
        return v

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

    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:4028",
        "http://localhost:8000",
    ]
    """
    List of allowed CORS origins.

    These are the frontend URLs that are allowed to make cross-origin
    requests to the API. In production, this should be restricted
    to your actual frontend domain.
    """

    @field_validator("BACKEND_CORS_ORIGINS", check_fields=False)
    @classmethod
    def validate_cors_origins(cls, v: list[str]) -> list[str]:
        """Reject wildcard CORS origins because allow_credentials=True is enabled."""
        if "*" in v:
            raise ValueError("BACKEND_CORS_ORIGINS cannot contain '*' when allow_credentials=True")
        return v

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

    MPESA_CALLBACK_ALLOWED_IPS: list[str] = []
    """Optional allowlist of Safaricom Daraja callback IPv4/IPv6 addresses or CIDRs."""

    MPESA_CALLBACK_TOKEN: str = ""
    """Optional secret token required on M-PESA callback URL (?token= or X-Callback-Token)."""

    TRUSTED_PROXY_CIDRS: list[str] = ["127.0.0.1/32", "::1/128"]
    """CIDRs of trusted reverse proxies allowed to supply X-Forwarded-For."""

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

    SKIP_PRIVILEGED_MFA_ENROLLMENT: bool = False
    """Local dev only: allow privileged login without MFA enrollment first."""

    PASSWORD_HIBP_CHECK_ENABLED: bool = False
    """Enable online HaveIBeenPwned k-anonymity screening during password registration/reset."""

    WEBAUTHN_RP_ID: str | None = None
    """Optional WebAuthn Relying Party ID (defaults to hostname from FRONTEND_URL)."""

    WEBAUTHN_ORIGIN: str | None = None
    """Optional WebAuthn expected origin (defaults to FRONTEND_URL)."""

    DEFAULT_ESTATE_CODE: str = "SILVERBIRCH"
    """Assign new self-registrations to this estate tenant when it exists."""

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
    # Frontend Configuration
    # =========================================================================

    FRONTEND_URL: str = "http://localhost:4028"
    """Frontend application URL for redirects and links (password reset, emails).

    Override with the public HTTPS origin in staging/production.
    """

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

    def model_post_init(self, __context) -> None:
        """
        Post-initialization validation.

        Enforces production requirements that cannot be checked during
        field validation (e.g., we need all fields to be loaded first).
        Raises ValueError if production environment lacks required secrets.
        """
        if self.ENVIRONMENT == "development":
            # HttpOnly cookies on http://localhost must not use Secure/Strict defaults.
            object.__setattr__(self, "COOKIE_SECURE", False)
            if self.COOKIE_SAMESITE.lower() == "strict":
                object.__setattr__(self, "COOKIE_SAMESITE", "lax")

        if self.ENVIRONMENT in ("staging", "production"):
            if self.SKIP_PRIVILEGED_MFA_ENROLLMENT:
                raise ValueError(
                    "SKIP_PRIVILEGED_MFA_ENROLLMENT must be False in staging/production."
                )
            if not self.JWT_PRIVATE_KEY or self.JWT_PRIVATE_KEY == "":
                raise ValueError(
                    "JWT_PRIVATE_KEY is required in staging/production. "
                    "Provide via secure environment/secret injection "
                    "(JWT_PRIVATE_KEY env var). Key files are NOT "
                    "auto-discovered from the filesystem."
                )
            if not self.JWT_PUBLIC_KEY or self.JWT_PUBLIC_KEY == "":
                raise ValueError(
                    "JWT_PUBLIC_KEY is required in staging/production. "
                    "This should be derived from JWT_PRIVATE_KEY or provided separately."
                )
            if not self.SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    f"SECRET_KEY must be at least 32 characters in staging/production. "
                    f"Current length: {len(self.SECRET_KEY)}"
                )


# Global settings instance - use this throughout the application
settings = Settings()
