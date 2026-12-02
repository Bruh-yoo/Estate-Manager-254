"""
Maintenance endpoints.

This module provides the maintenance API endpoints:
- Maintenance request management
- Work order tracking
- Vendor management
- Asset management
"""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    apply_estate_filter,
    assert_owner_or_privileged,
    assert_same_estate,
    check_resource_ownership,
    get_current_user,
    get_request_estate_id,
    is_privileged,
    require_roles,
)
from app.db.session import get_db
from app.models.maintenance import Asset, MaintenanceRequest, MaintenanceWorkOrder, Vendor
from app.models.user import User
from app.schemas.maintenance import (
    AssetCreate,
    AssetResponse,
    AssetUpdate,
    MaintenanceRequestCreate,
    MaintenanceRequestResponse,
    MaintenanceRequestUpdate,
    VendorCreate,
    VendorResponse,
    VendorUpdate,
    WorkOrderCreate,
    WorkOrderResponse,
    WorkOrderUpdate,
)

router = APIRouter()


# ============================================================================
# Maintenance Request Endpoints
# ============================================================================


@router.get("/requests", response_model=List[MaintenanceRequestResponse])
async def list_maintenance_requests(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = None,
    member_id: Optional[str] = None,
    estate_id: Optional[int] = None,
) -> Any:
    """
    List maintenance requests.

    Tenant isolation: scoped to the caller's estate. Superadmins may pass
    ``?estate_id=``; other callers cannot cross estates.
    """
    _ = estate_id
    scope = get_request_estate_id(request, current_user)
    query = select(MaintenanceRequest)
    query = apply_estate_filter(query, MaintenanceRequest, scope)

    if status:
        query = query.where(MaintenanceRequest.status == status)
    if member_id:
        query = query.where(MaintenanceRequest.member_id == member_id)
    if not is_privileged(current_user):
        query = query.where(
            (MaintenanceRequest.requested_by == current_user.id)
            | (MaintenanceRequest.member_id == current_user.id)
        )

    query = query.order_by(MaintenanceRequest.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    requests = result.scalars().all()
    return requests


@router.post("/requests", response_model=MaintenanceRequestResponse)
async def create_maintenance_request(
    request_data: MaintenanceRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Create a new maintenance request.

    Args:
        request_data: Request creation data
        db: Database session

    Returns:
        Created MaintenanceRequestResponse
    """
    from datetime import datetime
    from uuid import UUID

    data = request_data.model_dump()

    # Map category to issue_type for the model
    if "category" in data:
        data["issue_type"] = data.pop("category")

    # Set required model fields — current_user is a User ORM object
    data["requested_by"] = (
        UUID(str(current_user.id)) if isinstance(current_user.id, str) else current_user.id
    )
    data["requested_at"] = datetime.utcnow()
    # Prevent non-privileged callers from spoofing another member_id.
    if data.get("member_id") is not None:
        if isinstance(data["member_id"], str):
            data["member_id"] = UUID(data["member_id"])
        if not is_privileged(current_user) and str(data["member_id"]) != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: cannot create maintenance request for another member",
            )
    else:
        data["member_id"] = data["requested_by"]

    # Tenant scope follows the caller's estate; cross-estate writes are rejected.
    if data.get("estate_id") is not None:
        assert_same_estate(current_user, data["estate_id"])
    else:
        scope = getattr(current_user, "estate_id", None)
        if scope is None:
            member = getattr(current_user, "member", None)
            scope = getattr(member, "estate_id", None) if member is not None else None
        if scope is not None:
            data["estate_id"] = scope

    request = MaintenanceRequest(**data)
    db.add(request)
    await db.commit()
    await db.refresh(request)
    return request


@router.get("/requests/{request_id}", response_model=MaintenanceRequestResponse)
async def get_maintenance_request(
    request_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Get a specific maintenance request.

    BOLA: non-privileged callers may only read their own requests.

    Args:
        request_id: Request ID
        db: Database session

    Returns:
        MaintenanceRequestResponse
    """
    result = await db.execute(select(MaintenanceRequest).where(MaintenanceRequest.id == request_id))
    request = result.scalar_one_or_none()

    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Maintenance request not found",
        )

    assert_owner_or_privileged(
        current_user, [getattr(request, "member_id", None), getattr(request, "requested_by", None)]
    )
    assert_same_estate(current_user, getattr(request, "estate_id", None))
    return request


@router.put("/requests/{request_id}", response_model=MaintenanceRequestResponse)
async def update_maintenance_request(
    request_id: int,
    request_data: MaintenanceRequestUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Update a maintenance request.

    BOLA: non-privileged callers may only update their own requests.

    Args:
        request_id: Request ID
        request_data: Update data
        db: Database session

    Returns:
        Updated MaintenanceRequestResponse
    """
    result = await db.execute(select(MaintenanceRequest).where(MaintenanceRequest.id == request_id))
    request = result.scalar_one_or_none()

    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Maintenance request not found",
        )

    assert_owner_or_privileged(
        current_user, [getattr(request, "member_id", None), getattr(request, "requested_by", None)]
    )
    assert_same_estate(current_user, getattr(request, "estate_id", None))

    updates = request_data.model_dump(exclude_unset=True)
    if not is_privileged(current_user):
        # Prevent mass assignment of workflow/tenant fields by non-privileged callers.
        allowed_owner_fields = {"title", "description", "category", "priority", "photo_urls"}
        updates = {k: v for k, v in updates.items() if k in allowed_owner_fields}
    elif "estate_id" in updates and updates["estate_id"] is not None:
        assert_same_estate(current_user, updates["estate_id"])

    if "category" in updates:
        updates["issue_type"] = updates.pop("category")

    for field, value in updates.items():
        setattr(request, field, value)

    await db.commit()
    await db.refresh(request)
    return request


# ============================================================================
# Work Order Endpoints
# ============================================================================


@router.get("/work-orders", response_model=List[WorkOrderResponse])
async def list_work_orders(
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = None,
) -> Any:
    """
    List work orders.

    Args:
        db: Database session
        status: Filter by status

    Returns:
        List of WorkOrderResponse objects
    """
    query = select(MaintenanceWorkOrder)

    if status:
        query = query.where(MaintenanceWorkOrder.status == status)

    query = query.order_by(MaintenanceWorkOrder.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    orders = result.scalars().all()
    return orders


@router.post("/work-orders", response_model=WorkOrderResponse)
async def create_work_order(
    order_data: WorkOrderCreate,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Create a new work order.

    Args:
        order_data: Work order creation data
        db: Database session

    Returns:
        Created WorkOrderResponse
    """
    from datetime import datetime

    data = order_data.model_dump()
    if not data.get("work_order_number"):
        data["work_order_number"] = f"WO-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    order = MaintenanceWorkOrder(**data)
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order


@router.get("/work-orders/{order_id}", response_model=WorkOrderResponse)
async def get_work_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Get a specific work order.

    Args:
        order_id: Work order ID
        db: Database session

    Returns:
        WorkOrderResponse
    """
    result = await db.execute(
        select(MaintenanceWorkOrder).where(MaintenanceWorkOrder.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Work order not found",
        )

    return order


@router.put("/work-orders/{order_id}", response_model=WorkOrderResponse)
async def update_work_order(
    order_id: int,
    order_data: WorkOrderUpdate,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Update a work order.

    Args:
        order_id: Work order ID
        order_data: Update data
        db: Database session

    Returns:
        Updated WorkOrderResponse
    """
    result = await db.execute(
        select(MaintenanceWorkOrder).where(MaintenanceWorkOrder.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Work order not found",
        )

    for field, value in order_data.model_dump(exclude_unset=True).items():
        setattr(order, field, value)

    await db.commit()
    await db.refresh(order)
    return order


# ============================================================================
# Vendor Endpoints
# ============================================================================


@router.get("/vendors", response_model=List[VendorResponse])
async def list_vendors(
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List vendors.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of VendorResponse objects
    """
    result = await db.execute(select(Vendor).where(Vendor.is_active).offset(skip).limit(limit))
    vendors = result.scalars().all()
    return vendors


@router.post("/vendors", response_model=VendorResponse)
async def create_vendor(
    vendor_data: VendorCreate,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Create a new vendor.

    Args:
        vendor_data: Vendor creation data
        db: Database session

    Returns:
        Created VendorResponse
    """
    vendor = Vendor(**vendor_data.model_dump())
    db.add(vendor)
    await db.commit()
    await db.refresh(vendor)
    return vendor


@router.get("/vendors/{vendor_id}", response_model=VendorResponse)
async def get_vendor(
    vendor_id: int,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Get a specific vendor.

    Args:
        vendor_id: Vendor ID
        db: Database session

    Returns:
        VendorResponse
    """
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    vendor = result.scalar_one_or_none()

    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found",
        )

    return vendor


@router.put("/vendors/{vendor_id}", response_model=VendorResponse)
async def update_vendor(
    vendor_id: int,
    vendor_data: VendorUpdate,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Update a vendor.

    Args:
        vendor_id: Vendor ID
        vendor_data: Update data
        db: Database session

    Returns:
        Updated VendorResponse
    """
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    vendor = result.scalar_one_or_none()

    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found",
        )

    for field, value in vendor_data.model_dump(exclude_unset=True).items():
        setattr(vendor, field, value)

    await db.commit()
    await db.refresh(vendor)
    return vendor


# ============================================================================
# Asset Endpoints
# ============================================================================


@router.get("/assets", response_model=List[AssetResponse])
async def list_assets(
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List assets.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of AssetResponse objects
    """
    result = await db.execute(select(Asset).offset(skip).limit(limit).order_by(Asset.name))
    assets = result.scalars().all()
    return assets


@router.post("/assets", response_model=AssetResponse)
async def create_asset(
    asset_data: AssetCreate,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Create a new asset.

    Args:
        asset_data: Asset creation data
        db: Database session

    Returns:
        Created AssetResponse
    """
    asset = Asset(**asset_data.model_dump())
    db.add(asset)
    await db.commit()
    await db.refresh(asset)
    return asset


@router.get("/assets/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: int,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Get a specific asset.

    Args:
        asset_id: Asset ID
        db: Database session

    Returns:
        AssetResponse
    """
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found",
        )

    return asset


@router.put("/assets/{asset_id}", response_model=AssetResponse)
async def update_asset(
    asset_id: int,
    asset_data: AssetUpdate,
    db: AsyncSession = Depends(get_db),
    _: list = Depends(require_roles("admin", "finance", "superadmin")),
) -> Any:
    """
    Update an asset.

    Args:
        asset_id: Asset ID
        asset_data: Update data
        db: Database session

    Returns:
        Updated AssetResponse
    """
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found",
        )

    for field, value in asset_data.model_dump(exclude_unset=True).items():
        setattr(asset, field, value)

    await db.commit()
    await db.refresh(asset)
    return asset
