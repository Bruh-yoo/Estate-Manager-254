from webauthn.helpers import base64url_to_bytes, bytes_to_base64url

from app.services.webauthn import WebAuthnService


def test_webauthn_challenge_roundtrip() -> None:
    """Generated WebAuthn challenges should survive JSON/base64url round-tripping."""
    options = WebAuthnService.get_registration_options(
        user_id="user-123",
        user_email="user@example.com",
        user_name="User Example",
    )

    challenge = options["challenge"]
    assert isinstance(challenge, str)
    assert bytes_to_base64url(base64url_to_bytes(challenge)) == challenge
