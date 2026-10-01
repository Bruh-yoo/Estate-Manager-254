#!/usr/bin/env python
"""Test runner that generates ephemeral RSA keys for RS256 JWT signing.

No private keys are embedded in the repository (secret-scanner safe).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def _ensure_test_rsa_env() -> None:
    """Generate an ephemeral RSA keypair for this process if unset."""
    if os.environ.get("JWT_PRIVATE_KEY") and os.environ.get("JWT_PUBLIC_KEY"):
        return
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_pem = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    os.environ["JWT_PRIVATE_KEY"] = private_pem
    os.environ["JWT_PUBLIC_KEY"] = public_pem
    os.environ.setdefault("JWT_ALGORITHM", "RS256")
    os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-characters-long!!")
    os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-characters!!")


def main() -> int:
    _ensure_test_rsa_env()
    backend = Path(__file__).resolve().parent
    args = [sys.executable, "-m", "pytest", *sys.argv[1:]] or [sys.executable, "-m", "pytest", "tests/"]
    if len(sys.argv) == 1:
        args = [sys.executable, "-m", "pytest", "tests/", "-q"]
    return subprocess.call(args, cwd=backend)


if __name__ == "__main__":
    raise SystemExit(main())
