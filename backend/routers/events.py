from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import date
from typing import List

from database import get_db
from models import CollegeEvent
from schemas import EventOut

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("/upcoming", response_model=List[EventOut])
async def upcoming_events(db: AsyncSession = Depends(get_db)):
    r = await db.execute(
        select(CollegeEvent)
        .where(CollegeEvent.event_date >= date.today())
        .order_by(CollegeEvent.event_date)
    )
    return r.scalars().all()


@router.get("", response_model=List[EventOut])
async def all_events(db: AsyncSession = Depends(get_db)):
    r = await db.execute(
        select(CollegeEvent).order_by(CollegeEvent.event_date.desc())
    )
    return r.scalars().all()
