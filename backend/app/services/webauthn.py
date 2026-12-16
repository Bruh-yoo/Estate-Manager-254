import json
from collections.abc import Sequence
from typing import Any, cast
from urllib.parse import urlparse

from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes
from webauthn.helpers.structs import (
    AttestationConveyancePreference,
    AuthenticatorAttachment,
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    PublicKeyCredentialType,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from app.core.config import settings


def _resolve_origin() -> str:
    return (settings.WEBAUTHN_ORIGIN or settings.FRONTEND_URL or "http://localhost:4028").rstrip("/")


def _resolve_rp_id() -> str:
    if settings.WEBAUTHN_RP_ID:
        return settings.WEBAUTHN_RP_ID
    parsed = urlparse(_resolve_origin())
    return parsed.hostname or "localhost"


class WebAuthnService:
    """Service for WebAuthn (Passkeys) logic."""

    RP_ID = _resolve_rp_id()
    RP_NAME = settings.PROJECT_NAME or "Estate Manager"
    ORIGIN = _resolve_origin()

    @classmethod
    def _rp_id(cls) -> str:
        return _resolve_rp_id()

    @classmethod
    def _origin(cls) -> str:
        return _resolve_origin()

    @classmethod
    def get_registration_options(
        cls,
        user_id: str,
        user_email: str,
        user_name: str,
        existing_credentials: Sequence[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Generate registration options for the frontend."""
        existing_credentials = list(existing_credentials or [])
        options = generate_registration_options(
            rp_id=cls._rp_id(),
            rp_name=cls.RP_NAME,
            user_name=user_email,
            user_id=user_id.encode("utf-8"),
            user_display_name=user_name,
            attestation=AttestationConveyancePreference.NONE,
            authenticator_selection=AuthenticatorSelectionCriteria(
                authenticator_attachment=AuthenticatorAttachment.PLATFORM,
                user_verification=UserVerificationRequirement.REQUIRED,
                resident_key=ResidentKeyRequirement.REQUIRED,
            ),
            exclude_credentials=[
                PublicKeyCredentialDescriptor(
                    id=base64url_to_bytes(str(credential["id"])),
                    type=PublicKeyCredentialType.PUBLIC_KEY,
                )
                for credential in existing_credentials
            ],
        )
        return cast(dict[str, Any], json.loads(options_to_json(options)))

    @classmethod
    def verify_registration(cls, response: dict[str, Any], challenge: str) -> Any:
        """Verify the registration response from the browser."""
        return verify_registration_response(
            credential=response,
            expected_challenge=base64url_to_bytes(challenge),
            expected_origin=cls._origin(),
            expected_rp_id=cls._rp_id(),
            require_user_verification=True,
        )

    @classmethod
    def get_authentication_options(
        cls,
        existing_credentials: Sequence[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Generate authentication options for the login challenge."""
        existing_credentials = list(existing_credentials or [])
        options = generate_authentication_options(
            rp_id=cls._rp_id(),
            allow_credentials=[
                PublicKeyCredentialDescriptor(
                    id=base64url_to_bytes(str(credential["id"])),
                    type=PublicKeyCredentialType.PUBLIC_KEY,
                )
                for credential in existing_credentials
            ],
            user_verification=UserVerificationRequirement.REQUIRED,
        )
        return cast(dict[str, Any], json.loads(options_to_json(options)))

    @classmethod
    def verify_authentication(
        cls,
        response: dict[str, Any],
        challenge: str,
        credential: dict[str, Any],
    ) -> Any:
        """Verify the authentication response from the browser."""
        return verify_authentication_response(
            credential=response,
            expected_challenge=base64url_to_bytes(challenge),
            expected_origin=cls._origin(),
            expected_rp_id=cls._rp_id(),
            credential_public_key=base64url_to_bytes(str(credential["public_key"])),
            credential_current_sign_count=int(credential["sign_count"]),
            require_user_verification=True,
        )
