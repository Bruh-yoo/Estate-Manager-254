import pytest
from fastapi import HTTPException

from app.core.deps import bind_token_rls_context


class _FakeDialect:
    name = "sqlite"


class _FakeBind:
    dialect = _FakeDialect()


class _FakeSession:
    def __init__(self):
        self.statements = []

    def get_bind(self):
        return _FakeBind()

    async def execute(self, statement, parameters=None):
        self.statements.append((str(statement), parameters))


@pytest.mark.asyncio
async def test_reset_or_mfa_token_estate_claim_is_bound(monkeypatch):
    from app.db.session import get_rls_estate_id, set_rls_estate_id

    db = _FakeSession()
    set_rls_estate_id(None)
    await bind_token_rls_context(db, {"estate_id": 42})
    assert get_rls_estate_id() == 42


@pytest.mark.asyncio
async def test_token_with_bad_estate_claim_is_rejected():
    db = _FakeSession()
    with pytest.raises(HTTPException) as exc:
        await bind_token_rls_context(db, {"estate_id": "invalid"})
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_token_without_estate_claim_fails_closed():
    from app.db.session import (
        get_rls_bypass,
        get_rls_estate_id,
        set_rls_bypass,
        set_rls_estate_id,
    )

    db = _FakeSession()
    set_rls_estate_id(99)
    set_rls_bypass(True)
    await bind_token_rls_context(db, {})
    assert get_rls_estate_id() is None
    assert get_rls_bypass() is False
    assert db.statements == []
