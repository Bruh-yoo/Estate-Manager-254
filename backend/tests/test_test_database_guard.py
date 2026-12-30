import os
import subprocess
import sys
from pathlib import Path


def test_conftest_refuses_estate_db_as_test_target():
    backend_root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["DATABASE_URL"] = "postgresql+asyncpg://test_user:placeholder@localhost:5433/estate_db"
    env.pop("PYTEST_ALLOW_SQLITE", None)
    env.pop("CI", None)
    env.pop("GITHUB_ACTIONS", None)
    env.pop("GITLAB_CI", None)

    result = subprocess.run(
        [sys.executable, "-c", "import runpy; runpy.run_path('tests/conftest.py')"],
        cwd=backend_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    combined = result.stdout + result.stderr
    assert result.returncode != 0
    assert "Refusing to run tests unless DATABASE_URL explicitly targets test_estate_db" in combined
    assert "placeholder" not in combined

    env["DATABASE_URL"] = "postgresql+asyncpg://test_user:placeholder@localhost:5433/estate_db"
    result = subprocess.run(
        [sys.executable, "-c", "import runpy; runpy.run_path('tests/conftest.py')"],
        cwd=backend_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Refusing to run tests unless DATABASE_URL explicitly targets test_estate_db" in (
        result.stdout + result.stderr
    )
