from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from datetime import datetime
from typing import List, Optional

from database import get_db
from models import Timetable, Student
from schemas import TimetableSlotOut
from routers.auth import get_current_student

router = APIRouter(prefix="/timetable", tags=["Timetable"])

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@router.get("/today", response_model=List[TimetableSlotOut])
async def today_timetable(
    current: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Today's classes for the logged-in student."""
    today = DAYS[datetime.now().weekday()]
    r = await db.execute(
        select(Timetable)
        .where(
            Timetable.department_id == current.department_id,
            Timetable.semester == current.semester,
            Timetable.section == current.section,
            Timetable.day_of_week == today,
        )
        .options(selectinload(Timetable.subject))
        .order_by(Timetable.period_number)
    )
    return r.scalars().all()


@router.get("/day", response_model=List[TimetableSlotOut])
async def day_timetable(
    day: str = Query(..., description="e.g. Monday"),
    current: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Classes for a specific day."""
    r = await db.execute(
        select(Timetable)
        .where(
            Timetable.department_id == current.department_id,
            Timetable.semester == current.semester,
            Timetable.section == current.section,
            Timetable.day_of_week == day.capitalize(),
        )
        .options(selectinload(Timetable.subject))
        .order_by(Timetable.period_number)
    )
    return r.scalars().all()


@router.get("/full", response_model=List[TimetableSlotOut])
async def full_timetable(
    current: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Full weekly timetable."""
    r = await db.execute(
        select(Timetable)
        .where(
            Timetable.department_id == current.department_id,
            Timetable.semester == current.semester,
            Timetable.section == current.section,
        )
        .options(selectinload(Timetable.subject))
        .order_by(Timetable.day_of_week, Timetable.period_number)
    )
    return r.scalars().all()
