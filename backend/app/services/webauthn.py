from typing import Dict, Any, List
import webauthn
import json
from webauthn import (
    generate_registration_options,
    verify_registration_response,
    generate_authentication_options,
    verify_authentication_response,
    options_to_json,
)
from webauthn.helpers.structs import (
    RegistrationCredential,
    AuthenticatorSelectionCriteria,
    UserVerificationRequirement,
    AuthenticatorAttachment,
)
from webauthn.helpers import bytes_to_base64url, base64url_to_bytes

class WebAuthnService:
    """Service for WebAuthn (Passkeys) logic."""

    RP_ID = "localhost"  # Should be configurable in production
    RP_NAME = "Estate Manager"
    ORIGIN = "http://localhost:3000"  # Should be configurable in production

    @classmethod
    def get_registration_options(cls, user_id: str, user_email: str, user_name: str, existing_credentials: List[Dict] = []):
        """Generate registration options for the frontend."""
        options = generate_registration_options(
            rp_id=cls.RP_ID,
            rp_name=cls.RP_NAME,
            user_id=user_id,
            user_name=user_email,
            user_display_name=user_name,
            attestation_preference="none",
            authenticator_selection=AuthenticatorSelectionCriteria(
                authenticator_attachment=AuthenticatorAttachment.PLATFORM,
                user_verification=UserVerificationRequirement.REQUIRED,
                resident_key="required",
            ),
            exclude_credentials=[
                {"id": base64url_to_bytes(c["id"]), "type": "public-key"}
                for c in existing_credentials
            ],
        )
        return json.loads(options_to_json(options))

    @classmethod
    def verify_registration(cls, response: Dict, challenge: str):
        """Verify the registration response from the browser."""
        return verify_registration_response(
            credential=response,
            expected_challenge=challenge,
            expected_origin=cls.ORIGIN,
            expected_rp_id=cls.RP_ID,
            require_user_verification=True,
        )

    @classmethod
    def get_authentication_options(cls, existing_credentials: List[Dict] = []):
        """Generate authentication options for the login challenge."""
        options = generate_authentication_options(
            rp_id=cls.RP_ID,
            allow_credentials=[
                {"id": base64url_to_bytes(c["id"]), "type": "public-key"}
                for c in existing_credentials
            ],
            user_verification=UserVerificationRequirement.REQUIRED,
        )
        return json.loads(options_to_json(options))

    @classmethod
    def verify_authentication(cls, response: Dict, challenge: str, credential: Dict):
        """Verify the authentication response from the browser."""
        return verify_authentication_response(
            credential=response,
            expected_challenge=challenge,
            expected_origin=cls.ORIGIN,
            expected_rp_id=cls.RP_ID,
            credential_public_key=base64url_to_bytes(credential["public_key"]),
            credential_current_sign_count=credential["sign_count"],
            require_user_verification=True,
        )
