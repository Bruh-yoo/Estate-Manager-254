"""
Finance API endpoints - GL accounts, transactions, reconciliation, reports.

Routes:
  POST   /api/v1/finance/gl-accounts
  GET    /api/v1/finance/gl-accounts
  GET    /api/v1/finance/gl-accounts/{id}
  PUT    /api/v1/finance/gl-accounts/{id}
  DELETE /api/v1/finance/gl-accounts/{id}

  POST   /api/v1/finance/transactions
  GET    /api/v1/finance/transactions
  GET    /api/v1/finance/transactions/{id}
  PUT    /api/v1/finance/transactions/{id}
  DELETE /api/v1/finance/transactions/{id}

  POST   /api/v1/finance/reconcile
  GET    /api/v1/finance/reconcile
  GET    /api/v1/finance/trial-balance

  GET    /api/v1/finance/cash-flow-forecast
  POST   /api/v1/finance/cash-flow-forecast

  GET    /api/v1/finance/summary
"""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    assert_same_estate,
    get_caller_estate_id,
    get_current_user,
)
from app.core.security import verify_permission
from app.db.session import get_db
from app.models.user import User
from app.schemas.finance import (
    AccountSummary,
    CashFlowForecastCreate,
    CashFlowForecastResponse,
    FinancialSummary,
    GLAccountCreate,
    GLAccountResponse,
    GLAccountUpdate,
    ReconciliationCreate,
    ReconciliationResponse,
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
    TrialBalanceResponse,
)
from app.services.audit import AuditService
from app.services.finance import FinanceService

router = APIRouter(tags=["Finance"])


# ==================== GL ACCOUNTS ====================


@router.post("/gl-accounts", response_model=GLAccountResponse, status_code=status.HTTP_201_CREATED)
async def create_gl_account(
    data: GLAccountCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GLAccountResponse:
    """Create a new GL account."""
    await verify_permission(current_user, "finance:write", db)

    service = FinanceService(db)
    account = await service.create_gl_account(
        data, estate_id=get_caller_estate_id(current_user)
    )
    await AuditService.log_safe(
        db=db,
        action="finance.gl_account_created",
        user_id=current_user.id,
        resource_type="gl_account",
        resource_id=str(account.id),
        new_values={"code": account.code, "account_type": account.account_type},
    )
    await db.commit()
    return GLAccountResponse.model_validate(account)


@router.delete("/gl-accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_gl_account(
    account_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete GL account."""
    await verify_permission(current_user, "finance:write", db)

    service = FinanceService(db)
    existing = await service.get_gl_account(account_id)
    if not existing:
        raise HTTPException(status_code=404, detail="GL account not found")
    assert_same_estate(current_user, existing.estate_id)
    try:
        success = await service.delete_gl_account(account_id)
        if not success:
            raise HTTPException(status_code=404, detail="GL account not found")
        await AuditService.log_safe(
            db=db,
            action="finance.gl_account_deleted",
            user_id=current_user.id,
            resource_type="gl_account",
            resource_id=str(account_id),
            risk_score=0.5,
        )
        await db.commit()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=type(e).__name__)


@router.get("/gl-accounts", response_model=dict)
async def list_gl_accounts(
    account_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List GL accounts."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    accounts, total = await service.list_gl_accounts(
        account_type=account_type,
        is_active=is_active,
        skip=skip,
        limit=limit,
        estate_id=get_caller_estate_id(current_user),
    )
    return {
        "items": accounts,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/gl-accounts/{account_id}", response_model=GLAccountResponse)
async def get_gl_account(
    account_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GLAccountResponse:
    """Get GL account by ID."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    account = await service.get_gl_account(account_id)

    if not account:
        raise HTTPException(status_code=404, detail="GL account not found")
    assert_same_estate(current_user, account.estate_id)

    return GLAccountResponse.model_validate(account)


@router.put("/gl-accounts/{account_id}", response_model=GLAccountResponse)
async def update_gl_account(
    account_id: int,
    data: GLAccountUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GLAccountResponse:
    """Update GL account."""
    await verify_permission(current_user, "finance:write", db)

    service = FinanceService(db)
    existing = await service.get_gl_account(account_id)
    if not existing:
        raise HTTPException(status_code=404, detail="GL account not found")
    assert_same_estate(current_user, existing.estate_id)
    account = await service.update_gl_account(account_id, data)

    if not account:
        raise HTTPException(status_code=404, detail="GL account not found")

    await AuditService.log_safe(
        db=db,
        action="finance.gl_account_updated",
        user_id=current_user.id,
        resource_type="gl_account",
        resource_id=str(account.id),
        new_values=data.model_dump(exclude_unset=True),
        risk_score=0.3,
    )
    await db.commit()
    return GLAccountResponse.model_validate(account)


# ==================== TRANSACTIONS ====================


@router.post(
    "/transactions", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED
)
async def create_transaction(
    data: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    """Create a new transaction."""
    await verify_permission(current_user, "finance:write", db)

    service = FinanceService(db)
    try:
        account = await service.get_gl_account(data.gl_account_id)
        if account:
            assert_same_estate(current_user, account.estate_id)
        transaction = await service.create_transaction(
            data, current_user.id, estate_id=get_caller_estate_id(current_user)
        )
        await AuditService.log_safe(
            db=db,
            action="finance.transaction_created",
            user_id=current_user.id,
            resource_type="transaction",
            resource_id=str(transaction.id) if transaction else None,
            new_values={
                "gl_account_id": data.gl_account_id,
                "amount": str(data.amount),
                "transaction_type": data.transaction_type,
            },
            risk_score=0.3,
        )
        await db.commit()
        return TransactionResponse.model_validate(transaction)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=type(e).__name__)


@router.get("/transactions", response_model=dict)
async def list_transactions(
    account_id: Optional[int] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    is_reconciled: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List transactions."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    transactions, total = await service.list_transactions(
        account_id=account_id,
        start_date=start_date,
        end_date=end_date,
        is_reconciled=is_reconciled,
        skip=skip,
        limit=limit,
        current_user=current_user,
    )
    return {
        "items": transactions,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    """Get transaction by ID."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    transaction = await service.get_transaction(transaction_id)

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    assert_same_estate(current_user, transaction.estate_id)

    return TransactionResponse.model_validate(transaction)


@router.put("/transactions/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: int,
    data: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    """Update transaction."""
    await verify_permission(current_user, "finance:write", db)

    service = FinanceService(db)
    existing = await service.get_transaction(transaction_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Transaction not found")
    assert_same_estate(current_user, existing.estate_id)
    transaction = await service.update_transaction(transaction_id, data)

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    await db.commit()
    return TransactionResponse.model_validate(transaction)


@router.delete("/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete transaction."""
    await verify_permission(current_user, "finance:write", db)

    service = FinanceService(db)
    existing = await service.get_transaction(transaction_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Transaction not found")
    assert_same_estate(current_user, existing.estate_id)
    success = await service.delete_transaction(transaction_id)
    if not success:
        raise HTTPException(status_code=404, detail="Transaction not found")
    await AuditService.log_safe(
        db=db,
        action="finance.transaction_deleted",
        user_id=current_user.id,
        resource_type="transaction",
        resource_id=str(transaction_id),
        risk_score=0.6,
    )
    await db.commit()


# ==================== RECONCILIATION ====================


@router.post(
    "/reconcile", response_model=ReconciliationResponse, status_code=status.HTTP_201_CREATED
)
async def create_reconciliation(
    data: ReconciliationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReconciliationResponse:
    """Create account reconciliation."""
    await verify_permission(current_user, "finance:reconcile", db)

    service = FinanceService(db)
    account = await service.get_gl_account(data.gl_account_id)
    if account:
        assert_same_estate(current_user, account.estate_id)
    reconciliation = await service.create_reconciliation(
        data, current_user.id, estate_id=get_caller_estate_id(current_user)
    )
    await AuditService.log_safe(
        db=db,
        action="finance.reconciliation_created",
        user_id=current_user.id,
        resource_type="reconciliation",
        resource_id=str(reconciliation.id),
        new_values={
            "gl_account_id": data.gl_account_id,
            "is_balanced": reconciliation.is_balanced,
        },
        risk_score=0.3,
    )
    await db.commit()
    return ReconciliationResponse.model_validate(reconciliation)


@router.get("/reconcile", response_model=dict)
async def list_reconciliations(
    account_id: Optional[int] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    is_balanced: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List reconciliation records."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    reconciliations, total = await service.list_reconciliations(
        account_id=account_id,
        start_date=start_date,
        end_date=end_date,
        is_balanced=is_balanced,
        skip=skip,
        limit=limit,
        current_user=current_user,
    )
    return {
        "items": reconciliations,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


# ==================== TRIAL BALANCE ====================


@router.get("/trial-balance", response_model=TrialBalanceResponse)
async def get_trial_balance(
    as_of_date: date = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrialBalanceResponse:
    """Get trial balance for a date."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)

    # Check if exists, generate if not
    trial_balance = await service.get_trial_balance(as_of_date)
    if not trial_balance:
        trial_balance = await service.generate_trial_balance(as_of_date, current_user.id)
        await db.commit()

    return TrialBalanceResponse.model_validate(trial_balance)


# ==================== CASH FLOW FORECAST ====================


@router.post(
    "/cash-flow-forecast",
    response_model=CashFlowForecastResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_cash_flow_forecast(
    data: CashFlowForecastCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CashFlowForecastResponse:
    """Create cash flow forecast."""
    await verify_permission(current_user, "finance:write", db)

    service = FinanceService(db)
    forecast = await service.create_cash_flow_forecast(
        month=data.month,
        year=data.year,
        user_id=current_user.id,
        opening_balance=data.opening_balance,
        projected_inflows=data.projected_inflows,
        projected_outflows=data.projected_outflows,
        confidence_level=data.confidence_level,
        notes=data.notes,
    )
    await db.commit()
    return CashFlowForecastResponse.model_validate(forecast)


@router.get("/cash-flow-forecast", response_model=dict)
async def list_cash_flow_forecasts(
    year: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List cash flow forecasts."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    forecasts, total = await service.list_cash_flow_forecasts(
        year=year,
        skip=skip,
        limit=limit,
    )
    return {
        "items": forecasts,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


# ==================== FINANCIAL REPORTS ====================


@router.get("/summary", response_model=FinancialSummary)
async def get_financial_summary(
    as_of_date: date = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FinancialSummary:
    """Get overall financial summary."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    summary = await service.get_financial_summary(
        as_of_date, current_user=current_user
    )

    if not summary:
        raise HTTPException(status_code=404, detail="No accounts found")

    return summary


@router.get("/account-summary/{account_id}", response_model=AccountSummary)
async def get_account_summary(
    account_id: int,
    start_date: date = Query(...),
    end_date: date = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AccountSummary:
    """Get account activity summary."""
    await verify_permission(current_user, "finance:read", db)

    service = FinanceService(db)
    account = await service.get_gl_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    assert_same_estate(current_user, account.estate_id)
    summary = await service.get_account_summary(account_id, start_date, end_date)

    if not summary:
        raise HTTPException(status_code=404, detail="Account not found")

    return summary
