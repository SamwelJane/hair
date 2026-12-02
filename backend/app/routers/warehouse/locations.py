from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.core.permissions import require_permission
from app.models.identity import User
from app.models.warehouse import Warehouse
from app.schemas.warehouse_locations import WarehouseCreateRequest, WarehouseOut
from app.services.audit import log_audit

router = APIRouter(prefix="/warehouse/locations", tags=["warehouse-locations"])


@router.get("", response_model=list[WarehouseOut])
async def list_locations(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_permission("packages.read")),
) -> list[WarehouseOut]:
    rows = (await db.execute(select(Warehouse).where(Warehouse.is_active.is_(True)).order_by(Warehouse.country, Warehouse.name))).scalars().all()
    return [WarehouseOut.model_validate(row, from_attributes=True) for row in rows]


@router.post("", response_model=WarehouseOut, status_code=201)
async def create_location(
    payload: WarehouseCreateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("warehouse.manage")),
) -> WarehouseOut:
    code = payload.code.strip().upper()
    country = payload.country.strip().upper()
    if await db.scalar(select(Warehouse.id).where(Warehouse.code == code)) is not None:
        raise HTTPException(status_code=409, detail="A warehouse with this code already exists.")
    warehouse = Warehouse(
        code=code, name=payload.name.strip(), type=payload.type, country=country,
        city=payload.city, address=payload.address, is_active=True,
    )
    db.add(warehouse)
    await db.flush()
    await log_audit(db, user_id=user.id, action="CREATE_WAREHOUSE_LOCATION", entity_type="Warehouse", entity_id=str(warehouse.id), metadata={"code": code, "country": country})
    await db.commit()
    await db.refresh(warehouse)
    return WarehouseOut.model_validate(warehouse, from_attributes=True)
