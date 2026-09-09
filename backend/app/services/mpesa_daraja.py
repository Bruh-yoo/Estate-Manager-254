"""Safaricom Daraja M-PESA STK Push client."""

from __future__ import annotations

import base64
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger()

SANDBOX_BASE = "https://sandbox.safaricom.co.ke"
PRODUCTION_BASE = "https://api.safaricom.co.ke"


class MpesaDarajaError(Exception):
    """Raised when Daraja API calls fail."""


class MpesaDarajaService:
    """Low-level Daraja OAuth + STK push integration."""

    def __init__(self) -> None:
        self.base_url = (
            PRODUCTION_BASE if settings.MPESA_ENVIRONMENT == "production" else SANDBOX_BASE
        )

    def is_configured(self) -> bool:
        return bool(
            settings.MPESA_CONSUMER_KEY
            and settings.MPESA_CONSUMER_SECRET
            and settings.MPESA_BUSINESS_SHORTCODE
            and settings.MPESA_PASSKEY
        )

    @staticmethod
    def normalize_phone(phone: str) -> str:
        digits = re.sub(r"\D", "", phone)
        if digits.startswith("254"):
            return digits
        if digits.startswith("0"):
            return f"254{digits[1:]}"
        if digits.startswith("7") or digits.startswith("1"):
            return f"254{digits}"
        raise MpesaDarajaError("Invalid Kenyan phone number. Use 07XX XXX XXX or 2547XX XXX XXX.")

    @staticmethod
    def _timestamp() -> str:
        return datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")

    def _password(self, timestamp: str) -> str:
        raw = f"{settings.MPESA_BUSINESS_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}"
        return base64.b64encode(raw.encode()).decode()

    async def get_access_token(self) -> str:
        auth = base64.b64encode(
            f"{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}".encode()
        ).decode()
        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers={"Authorization": f"Basic {auth}"})
        if response.status_code != 200:
            raise MpesaDarajaError(f"OAuth failed: {response.text}")
        token = response.json().get("access_token")
        if not token:
            raise MpesaDarajaError("OAuth response missing access_token")
        return str(token)

    async def initiate_stk_push(
        self,
        *,
        phone_number: str,
        amount: float,
        account_reference: str,
        description: str,
    ) -> dict[str, Any]:
        phone = self.normalize_phone(phone_number)
        timestamp = self._timestamp()
        payload = {
            "BusinessShortCode": settings.MPESA_BUSINESS_SHORTCODE,
            "Password": self._password(timestamp),
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(round(amount)),
            "PartyA": phone,
            "PartyB": settings.MPESA_BUSINESS_SHORTCODE,
            "PhoneNumber": phone,
            "CallBackURL": settings.MPESA_CALLBACK_URL,
            "AccountReference": account_reference[:12],
            "TransactionDesc": description[:100],
        }

        token = await self.get_access_token()
        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
            )

        data = response.json()
        if response.status_code != 200 or data.get("ResponseCode") != "0":
            logger.error("stk_push_failed", response=data)
            raise MpesaDarajaError(
                data.get("errorMessage") or data.get("ResponseDescription") or "STK push failed"
            )

        return {
            "merchant_request_id": data["MerchantRequestID"],
            "checkout_request_id": data["CheckoutRequestID"],
            "response_description": data.get("ResponseDescription", "STK push sent"),
        }

    def simulate_stk_push(
        self,
        *,
        phone_number: str,
        amount: float,
        account_reference: str,
    ) -> dict[str, Any]:
        """Sandbox-style simulated STK when Daraja credentials are not configured."""
        checkout_id = f"ws_CO_{uuid.uuid4().hex[:20]}"
        merchant_id = f"mock_{uuid.uuid4().hex[:12]}"
        logger.warning(
            "mpesa_simulation_mode",
            phone=phone_number,
            amount=amount,
            account_reference=account_reference,
        )
        return {
            "merchant_request_id": merchant_id,
            "checkout_request_id": checkout_id,
            "response_description": "Simulated STK push — configure MPESA_* env vars for live Daraja",
            "simulated": True,
        }

    @staticmethod
    def parse_callback(payload: dict[str, Any]) -> dict[str, Any]:
        callback = payload.get("Body", {}).get("stkCallback", {})
        metadata_items = callback.get("CallbackMetadata", {}).get("Item", [])
        metadata = {
            item.get("Name"): item.get("Value") for item in metadata_items if item.get("Name")
        }

        return {
            "merchant_request_id": callback.get("MerchantRequestID"),
            "checkout_request_id": callback.get("CheckoutRequestID"),
            "result_code": callback.get("ResultCode"),
            "result_description": callback.get("ResultDesc"),
            "amount": metadata.get("Amount"),
            "mpesa_receipt_number": metadata.get("MpesaReceiptNumber"),
            "phone_number": metadata.get("PhoneNumber"),
            "transaction_date": metadata.get("TransactionDate"),
        }
