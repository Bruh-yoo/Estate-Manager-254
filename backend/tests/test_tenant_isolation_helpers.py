"""Tenant isolation unit tests for estate scoping helpers."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.deps import (
    apply_estate_filter,
    assert_same_estate,
    get_request_estate_id,
)


class _QP(dict):
    def get(self, key, default=None):
        return super().get(key, default)


def _user(estate_id=None, roles=None):
    role_objs = []
    for name in roles or []:
        role_objs.append(SimpleNamespace(role=SimpleNamespace(name=name)))
    return SimpleNamespace(
        id=uuid4(),
        estate_id=estate_id,
        member=None,
        roles=role_objs,
    )


def test_get_request_estate_id_rejects_foreign_estate():
    user = _user(estate_id=1, roles=["admin"])
    request = SimpleNamespace(query_params=_QP(estate_id="2"))
    with pytest.raises(HTTPException) as exc:
        get_request_estate_id(request, user)
    assert exc.value.status_code == 403


def test_get_request_estate_id_allows_superadmin_cross_estate():
    user = _user(estate_id=1, roles=["superadmin"])
    request = SimpleNamespace(query_params=_QP(estate_id="2"))
    assert get_request_estate_id(request, user) == 2


def test_get_request_estate_id_defaults_to_caller_estate():
    user = _user(estate_id=7, roles=["admin"])
    request = SimpleNamespace(query_params=_QP())
    assert get_request_estate_id(request, user) == 7


def test_apply_estate_filter_fail_closed_when_unscoped():
    class Model:
        estate_id = SimpleNamespace()  # attribute presence only

    class FakeQuery:
        def __init__(self):
            self.clause = None

        def where(self, clause):
            self.clause = clause
            return self

    q = FakeQuery()
    out = apply_estate_filter(q, Model, None)
    assert out.clause is not None


def test_assert_same_estate_blocks_cross_tenant_admin():
    user = _user(estate_id=1, roles=["admin"])
    with pytest.raises(HTTPException) as exc:
        assert_same_estate(user, 2)
    assert exc.value.status_code == 403
