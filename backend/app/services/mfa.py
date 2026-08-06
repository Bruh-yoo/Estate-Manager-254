import pyotp
import qrcode
import io
import base64
from typing import Tuple, List
import secrets
import string

class MFAService:
    """Service for Multi-Factor Authentication logic."""

    @staticmethod
    def generate_totp_secret() -> str:
        """Generate a random base32 secret for TOTP."""
        return pyotp.random_base32()

    @staticmethod
    def get_totp_uri(email: str, secret: str, issuer_name: str = "EstateManager") -> str:
        """Generate TOTP provisioning URI."""
        return pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer_name)

    @staticmethod
    def generate_qr_code_base64(uri: str) -> str:
        """Generate a QR code image as a base64 string."""
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(uri)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        buffered = io.BytesIO()
        img.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode()

    @staticmethod
    def verify_totp(secret: str, code: str) -> bool:
        """Verify a TOTP code against a secret with a small window."""
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)

    @staticmethod
    def generate_backup_codes(count: int = 10) -> List[str]:
        """Generate a list of random backup codes."""
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric codes
            code = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
            codes.append(code)
        return codes
