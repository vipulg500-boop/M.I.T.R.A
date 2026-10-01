from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List

from database import get_db
from models import Faculty
from schemas import FacultyOut

router = APIRouter(prefix="/faculty", tags=["Faculty"])


@router.get("", response_model=List[FacultyOut])
async def list_faculty(
    department_id: int = Query(None),
    db: AsyncSession = Depends(get_db),
):
    q = select(Faculty)
    if department_id:
        q = q.where(Faculty.department_id == department_id)
    r = await db.execute(q.order_by(Faculty.name))
    return r.scalars().all()


@router.get("/search", response_model=List[FacultyOut])
async def search_faculty(
    name: str = Query(..., description="Faculty name to search"),
    db: AsyncSession = Depends(get_db),
):
    r = await db.execute(
        select(Faculty).where(Faculty.name.ilike(f"%{name}%"))
    )
    return r.scalars().all()
