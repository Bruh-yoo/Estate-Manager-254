import pytest

from .conftest import _validate_test_database_url

pytestmark = pytest.mark.no_database


def test_test_database_url_is_required_even_when_database_url_is_set(
    monkeypatch,
):
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://app:placeholder@db.example/estate_db",
    )

    with pytest.raises(ValueError, match="TEST_DATABASE_URL is required"):
        _validate_test_database_url()


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+asyncpg://estate_test_runner@remote.example:5433/" "test_estate_db",
        "postgresql+asyncpg://test_user@127.0.0.1:5433/test_estate_db",
        "postgresql+asyncpg://estate_test_runner@127.0.0.1:5433/estate_db",
        "postgresql+asyncpg://estate_test_runner@127.0.0.1:5433/"
        "test_estate_db?host=remote.example",
        "postgresql+asyncpg://estate_test_runner@127.0.0.1:5432/" "test_estate_db",
        "postgresql+asyncpg://estate_test_runner@127.0.0.1:15433/" "estate_db",
    ],
)
def test_test_database_url_rejects_unapproved_targets(url):
    with pytest.raises(ValueError, match="restricted test role"):
        _validate_test_database_url(url, is_ci=False)


def test_test_database_url_accepts_restricted_local_service():
    for port in (5433, 15433):
        url = "postgresql+asyncpg://estate_test_runner@127.0.0.1:" f"{port}/test_estate_db"
        assert _validate_test_database_url(url, is_ci=False) == url


def test_test_database_url_accepts_restricted_ci_service():
    url = "postgresql+asyncpg://estate_test_runner@127.0.0.1:5432/" "test_estate_db"

    assert _validate_test_database_url(url, is_ci=True) == url
