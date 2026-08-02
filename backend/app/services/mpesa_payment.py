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
from app.schemas.mpesa import MpesaStkPushRequest, MpesaStkPushResponse, MpesaStatusResponse
from app.services.mpesa_daraja import MpesaDarajaError, MpesaDarajaService
from app.services.payment import PaymentService

logger = structlog.get_logger()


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
                stk = self.daraja.simulate_stk_push(
                    phone_number=phone,
                    amount=amount,
                    account_reference=account_ref,
                )
                simulated = bool(stk.get("simulated"))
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
        parsed = MpesaDarajaService.parse_callback(payload)
        checkout_id = parsed.get("checkout_request_id")
        if not checkout_id:
            return {"ResultCode": 1, "ResultDesc": "Missing checkout request ID"}

        result = await self.db.execute(
            select(MPESTATransaction).where(MPESTATransaction.checkout_request_id == checkout_id)
        )
        mpesa_tx = result.scalar_one_or_none()
        if not mpesa_tx:
            logger.warning("mpesa_callback_unknown_checkout", checkout_request_id=checkout_id)
            return {"ResultCode": 0, "ResultDesc": "Accepted"}

        mpesa_tx.result_code = parsed.get("result_code")
        mpesa_tx.result_description = parsed.get("result_description")

        payment = await self.payment_service.get_by_id(mpesa_tx.payment_id) if mpesa_tx.payment_id else None

        if parsed.get("result_code") == 0:
            receipt = parsed.get("mpesa_receipt_number") or checkout_id
            mpesa_tx.status = "completed"
            mpesa_tx.transaction_id = str(receipt)
            if payment:
                payment.status = "completed"
                payment.reference = str(receipt)
                payment.mpesa_transaction_id = str(receipt)
                if payment.contribution_id:
                    await self._apply_contribution_payment(payment.contribution_id, float(payment.amount))
        else:
            mpesa_tx.status = "failed"
            if payment:
                payment.status = "failed"

        await self.db.commit()
        return {"ResultCode": 0, "ResultDesc": "Callback processed"}

    async def get_status(self, checkout_request_id: str) -> Optional[MpesaStatusResponse]:
        result = await self.db.execute(
            select(MPESTATransaction).where(MPESTATransaction.checkout_request_id == checkout_request_id)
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
            mpesa_receipt_number=mpesa_tx.transaction_id if mpesa_tx.status == "completed" else None,
            amount=Decimal(str(mpesa_tx.amount)),
            phone_number=mpesa_tx.phone_number,
        )

    async def _apply_contribution_payment(self, contribution_id: int, amount: float) -> None:
        result = await self.db.execute(select(Contribution).where(Contribution.id == contribution_id))
        contribution = result.scalar_one_or_none()
        if not contribution:
            return

        contribution.amount_paid = float(contribution.amount_paid or 0) + amount
        if contribution.amount_paid >= float(contribution.amount_due):
            contribution.status = "paid"
        elif contribution.amount_paid > 0:
            contribution.status = "partial"
        self.db.add(contribution)
