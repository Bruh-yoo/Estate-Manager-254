"""M-PESA STK push payment orchestration."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import Optional

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import Contribution, MPESTATransaction, Payment
from app.schemas.mpesa import MpesaStatusResponse, MpesaStkPushRequest, MpesaStkPushResponse
from app.services.mpesa_daraja import MpesaDarajaError, MpesaDarajaService
from app.services.payment import PaymentService

logger = structlog.get_logger()


class MpesaPaymentError(Exception):
    """Base exception for M-Pesa payment errors."""

    pass


class MpesaConfigurationError(MpesaPaymentError):
    """Raised when M-Pesa is not properly configured."""

    pass


class MpesaPaymentService:
    """Create pending payments and initiate Safaricom STK push."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.daraja = MpesaDarajaService()
        self.payment_service = PaymentService(db)

    async def initiate_stk_push(self, data: MpesaStkPushRequest) -> MpesaStkPushResponse:
        phone = MpesaDarajaService.normalize_phone(data.phone_number)
        account_ref = (data.account_reference or f"LEVY-{data.member_id.hex[:8]}").upper()
        amount = float(data.amount)
        simulated = False

        payment = Payment(
            member_id=data.member_id,
            contribution_id=data.contribution_id,
            amount=amount,
            payment_date=date.today(),
            payment_method="mpesa",
            reference=f"PENDING-{uuid.uuid4().hex[:12]}",
            status="pending",
        )
        self.db.add(payment)
        await self.db.flush()

        mpesa_tx = MPESTATransaction(
            transaction_id=f"PENDING-{uuid.uuid4().hex}",
            payment_id=payment.id,
            amount=amount,
            phone_number=phone,
            status="pending",
        )
        self.db.add(mpesa_tx)
        await self.db.flush()

        try:
            if self.daraja.is_configured():
                stk = await self.daraja.initiate_stk_push(
                    phone_number=phone,
                    amount=amount,
                    account_reference=account_ref,
                    description=data.description or "Estate levy payment",
                )
            else:
                # Fail-closed: M-Pesa not configured - do NOT simulate or complete payment
                raise MpesaConfigurationError(
                    "M-Pesa payment system is not configured. "
                    "Please configure MPESA_CONSUMER_KEY, MPESA_CONSUMER_SECRET, "
                    "MPESA_BUSINESS_SHORTCODE, and MPESA_PASSKEY environment variables."
                )
        except MpesaConfigurationError:
            # Configuration error - payment should not be created
            raise
        except MpesaDarajaError as exc:
            payment.status = "failed"
            mpesa_tx.status = "failed"
            mpesa_tx.result_description = str(exc)
            await self.db.commit()
            raise

        mpesa_tx.merchant_request_id = stk["merchant_request_id"]
        mpesa_tx.checkout_request_id = stk["checkout_request_id"]
        payment.reference = stk["checkout_request_id"]
        payment.mpesa_transaction_id = mpesa_tx.transaction_id

        if simulated:
            mpesa_tx.status = "completed"
            mpesa_tx.result_code = 0
            mpesa_tx.result_description = stk["response_description"]
            mpesa_tx.transaction_id = f"SIM-{stk['checkout_request_id']}"
            payment.status = "completed"
            payment.reference = mpesa_tx.transaction_id
            if data.contribution_id:
                await self._apply_contribution_payment(data.contribution_id, amount)

        await self.db.commit()
        await self.db.refresh(payment)
        await self.db.refresh(mpesa_tx)

        return MpesaStkPushResponse(
            payment_id=payment.id,
            mpesa_transaction_id=mpesa_tx.id,
            checkout_request_id=stk["checkout_request_id"],
            merchant_request_id=stk["merchant_request_id"],
            status=payment.status,
            message=stk["response_description"],
            simulated=simulated,
        )

    async def handle_callback(self, payload: dict) -> dict:
        """
        Handle M-Pesa callback with proper state machine and validation.

        Security requirements:
        1. CheckoutRequestID must exist and match a pending payment
        2. Payment must be in PENDING state (not already COMPLETED/FAILED)
        3. Amount must match expected payment amount
        4. MerchantRequestID and CheckoutRequestID must be idempotent
        5. ResultCode must be 0 (success) for completion
        """
        parsed = MpesaDarajaService.parse_callback(payload)
        checkout_id = parsed.get("checkout_request_id")
        if not checkout_id:
            return {"ResultCode": 1, "ResultDesc": "Missing checkout request ID"}

        result = await self.db.execute(
            select(MPESTATransaction)
            .where(MPESTATransaction.checkout_request_id == checkout_id)
            .with_for_update()
        )
        mpesa_tx = result.scalar_one_or_none()
        if not mpesa_tx:
            logger.warning("mpesa_callback_unknown_checkout", checkout_request_id=checkout_id)
            return {"ResultCode": 0, "ResultDesc": "Accepted"}

        # Validate transaction state - can only complete PENDING transactions
        if mpesa_tx.status != "pending":
            logger.info(
                "mpesa_callback_duplicate_or_invalid",
                checkout_request_id=checkout_id,
                current_status=mpesa_tx.status,
            )
            return {"ResultCode": 0, "ResultDesc": "Already processed"}

        # Validate amount matches
        expected_amount = float(mpesa_tx.amount)
        callback_amount = parsed.get("amount")
        if callback_amount is not None and float(callback_amount) != expected_amount:
            logger.error(
                "mpesa_callback_amount_mismatch",
                checkout_request_id=checkout_id,
                expected_amount=expected_amount,
                callback_amount=callback_amount,
            )
            mpesa_tx.result_code = 1
            mpesa_tx.result_description = "Amount mismatch"
            await self.db.commit()
            return {"ResultCode": 1, "ResultDesc": "Amount mismatch"}

        # Validate ResultCode
        result_code = parsed.get("result_code")
        receipt = parsed.get("mpesa_receipt_number") or checkout_id

        if result_code == 0:
            # Success - update to COMPLETED
            mpesa_tx.status = "completed"
            mpesa_tx.transaction_id = str(receipt)
            mpesa_tx.result_code = 0
            mpesa_tx.result_description = parsed.get("result_description") or "Payment completed"

            # Update associated payment
            if mpesa_tx.payment_id:
                payment = await self.payment_service.get_by_id(mpesa_tx.payment_id)
                if payment:
                    if payment.status != "pending":
                        logger.warning(
                            "mpesa_callback_payment_not_pending",
                            payment_id=payment.id,
                            current_status=payment.status,
                        )
                        return {"ResultCode": 1, "ResultDesc": "Payment not in pending state"}

                    payment.status = "completed"
                    payment.reference = str(receipt)
                    payment.mpesa_transaction_id = str(receipt)

                    # Update contribution if applicable
                    if payment.contribution_id:
                        await self._apply_contribution_payment(
                            payment.contribution_id, float(payment.amount)
                        )
        else:
            # Failure - update to FAILED
            mpesa_tx.status = "failed"
            mpesa_tx.result_code = result_code
            mpesa_tx.result_description = parsed.get("result_description") or "Payment failed"

            # Update associated payment
            if mpesa_tx.payment_id:
                payment = await self.payment_service.get_by_id(mpesa_tx.payment_id)
                if payment:
                    payment.status = "failed"

        await self.db.commit()
        return {"ResultCode": 0, "ResultDesc": "Callback processed"}

    async def get_status(self, checkout_request_id: str) -> Optional[MpesaStatusResponse]:
        result = await self.db.execute(
            select(MPESTATransaction).where(
                MPESTATransaction.checkout_request_id == checkout_request_id
            )
        )
        mpesa_tx = result.scalar_one_or_none()
        if not mpesa_tx:
            return None

        return MpesaStatusResponse(
            checkout_request_id=checkout_request_id,
            payment_id=mpesa_tx.payment_id,
            status=mpesa_tx.status,
            result_code=mpesa_tx.result_code,
            result_description=mpesa_tx.result_description,
            mpesa_receipt_number=(
                mpesa_tx.transaction_id if mpesa_tx.status == "completed" else None
            ),
            amount=Decimal(str(mpesa_tx.amount)),
            phone_number=mpesa_tx.phone_number,
        )

    async def _apply_contribution_payment(self, contribution_id: int, amount: float) -> None:
        result = await self.db.execute(
            select(Contribution).where(Contribution.id == contribution_id)
        )
        contribution = result.scalar_one_or_none()
        if not contribution:
            return

        contribution.amount_paid = float(contribution.amount_paid or 0) + amount
        if contribution.amount_paid >= float(contribution.amount_due):
            contribution.status = "paid"
        elif contribution.amount_paid > 0:
            contribution.status = "partial"
        self.db.add(contribution)
