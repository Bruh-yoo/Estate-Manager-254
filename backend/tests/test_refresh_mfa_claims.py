import pytest

from app.api.v1.endpoints.auth import _refresh_has_verified_mfa
from app.core.security import create_refresh_token, decode_token

pytestmark = pytest.mark.no_database


def test_legacy_refresh_token_mfa_claim_does_not_prove_verification():
    token = create_refresh_token("user-1", mfa_authenticated=True)

    payload = decode_token(token)

    assert payload["mfa_auth"] is True
    assert payload["mfa_verified"] is False
    assert not _refresh_has_verified_mfa(payload)


def test_only_explicit_mfa_verified_refresh_claim_is_accepted():
    token = create_refresh_token(
        "user-1",
        mfa_authenticated=True,
        mfa_verified=True,
    )

    assert _refresh_has_verified_mfa(decode_token(token))
