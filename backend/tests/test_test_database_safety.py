import pytest

from .conftest import IS_CI_ENVIRONMENT, TEST_DATABASE_ROLE, _validate_test_database_url

pytestmark = pytest.mark.no_database


def test_test_database_url_requires_explicit_configuration(monkeypatch):
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)

    with pytest.raises(ValueError, match="TEST_DATABASE_URL is required"):
        _validate_test_database_url()


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+asyncpg://estate_test_runner@postgres:5432/test_estate_db",
        "postgresql+asyncpg://test_user@postgres-test:5432/test_estate_db",
        "postgresql+asyncpg://estate_test_runner@postgres-test:5432/estate_db",
    ],
)
def test_test_database_url_rejects_non_test_targets(monkeypatch, url):
    monkeypatch.setenv("TEST_DATABASE_URL", url)

    with pytest.raises(ValueError, match="dedicated test database service"):
        _validate_test_database_url()


def test_test_database_url_accepts_the_configured_test_service(monkeypatch):
    host = "127.0.0.1" if IS_CI_ENVIRONMENT else "postgres-test"
    url = f"postgresql+asyncpg://{TEST_DATABASE_ROLE}@{host}:5432/test_estate_db"
    monkeypatch.setenv("TEST_DATABASE_URL", url)

    assert _validate_test_database_url() == url
