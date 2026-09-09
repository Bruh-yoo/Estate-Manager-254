import json
from typing import Any, Dict, Sequence, cast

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


class WebAuthnService:
    """Service for WebAuthn (Passkeys) logic."""

    RP_ID = "localhost"  # Should be configurable in production
    RP_NAME = "Estate Manager"
    ORIGIN = "http://localhost:3000"  # Should be configurable in production

    @classmethod
    def get_registration_options(
        cls,
        user_id: str,
        user_email: str,
        user_name: str,
        existing_credentials: Sequence[Dict[str, Any]] | None = None,
    ) -> Dict[str, Any]:
        """Generate registration options for the frontend."""
        existing_credentials = list(existing_credentials or [])
        options = generate_registration_options(
            rp_id=cls.RP_ID,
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
        return cast(Dict[str, Any], json.loads(options_to_json(options)))

    @classmethod
    def verify_registration(cls, response: Dict[str, Any], challenge: str) -> Any:
        """Verify the registration response from the browser."""
        return verify_registration_response(
            credential=response,
            expected_challenge=base64url_to_bytes(challenge),
            expected_origin=cls.ORIGIN,
            expected_rp_id=cls.RP_ID,
            require_user_verification=True,
        )

    @classmethod
    def get_authentication_options(
        cls,
        existing_credentials: Sequence[Dict[str, Any]] | None = None,
    ) -> Dict[str, Any]:
        """Generate authentication options for the login challenge."""
        existing_credentials = list(existing_credentials or [])
        options = generate_authentication_options(
            rp_id=cls.RP_ID,
            allow_credentials=[
                PublicKeyCredentialDescriptor(
                    id=base64url_to_bytes(str(credential["id"])),
                    type=PublicKeyCredentialType.PUBLIC_KEY,
                )
                for credential in existing_credentials
            ],
            user_verification=UserVerificationRequirement.REQUIRED,
        )
        return cast(Dict[str, Any], json.loads(options_to_json(options)))

    @classmethod
    def verify_authentication(
        cls,
        response: Dict[str, Any],
        challenge: str,
        credential: Dict[str, Any],
    ) -> Any:
        """Verify the authentication response from the browser."""
        return verify_authentication_response(
            credential=response,
            expected_challenge=base64url_to_bytes(challenge),
            expected_origin=cls.ORIGIN,
            expected_rp_id=cls.RP_ID,
            credential_public_key=base64url_to_bytes(str(credential["public_key"])),
            credential_current_sign_count=int(credential["sign_count"]),
            require_user_verification=True,
        )
