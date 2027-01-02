import importlib.util
from pathlib import Path

import pytest


SEED_SCRIPT = Path(__file__).parents[1] / "scripts" / "seed_silverbirch.py"
SPEC = importlib.util.spec_from_file_location("seed_silverbirch", SEED_SCRIPT)
assert SPEC and SPEC.loader
seed_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seed_module)


def test_seed_requires_nonempty_operator_password(monkeypatch):
    monkeypatch.delenv("SEED_DEFAULT_PASSWORD", raising=False)

    with pytest.raises(RuntimeError, match="SEED_DEFAULT_PASSWORD must be set"):
        seed_module.require_configured_password()

    monkeypatch.setenv("SEED_DEFAULT_PASSWORD", "  ")
    with pytest.raises(RuntimeError, match="SEED_DEFAULT_PASSWORD must be set"):
        seed_module.require_configured_password()


def test_seed_reads_configured_password_without_printing(monkeypatch, capsys):
    monkeypatch.setenv("SEED_DEFAULT_PASSWORD", "operator supplied secret")

    value = seed_module.require_configured_password()

    assert value == "operator supplied secret"
    assert "operator supplied secret" not in capsys.readouterr().out
