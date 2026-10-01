from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List

from database import get_db
from models import BusRoute, BusStop
from schemas import BusRouteOut

router = APIRouter(prefix="/transport", tags=["Transport"])


@router.get("/routes", response_model=List[BusRouteOut])
async def all_routes(db: AsyncSession = Depends(get_db)):
    """List all bus routes with their stops."""
    r = await db.execute(
        select(BusRoute).options(selectinload(BusRoute.stops))
    )
    return r.scalars().all()


@router.get("/routes/{route_number}", response_model=BusRouteOut)
async def route_detail(route_number: str, db: AsyncSession = Depends(get_db)):
    """Details for a specific route number (e.g. R1)."""
    r = await db.execute(
        select(BusRoute)
        .where(BusRoute.route_number == route_number.upper())
        .options(selectinload(BusRoute.stops))
    )
    route = r.scalar_one_or_none()
    if not route:
        raise HTTPException(404, f"Route {route_number} not found")
    return route


@router.get("/search", response_model=List[BusRouteOut])
async def search_by_stop(
    stop: str = Query(..., description="Name of the bus stop"),
    db: AsyncSession = Depends(get_db),
):
    """Find routes that pass through a specific stop name."""
    r = await db.execute(
        select(BusStop).where(BusStop.stop_name.ilike(f"%{stop}%"))
    )
    stops = r.scalars().all()
    route_ids = list({s.route_id for s in stops})

    if not route_ids:
        return []

    r2 = await db.execute(
        select(BusRoute)
        .where(BusRoute.id.in_(route_ids))
        .options(selectinload(BusRoute.stops))
    )
    return r2.scalars().all()
