from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from datetime import date
from typing import List

from database import get_db
from models import Exam, Student, SeatingAllocation
from schemas import ExamOut, SeatingOut
from routers.auth import get_current_student

router = APIRouter(prefix="/exams", tags=["Exams"])


@router.get("/upcoming", response_model=List[ExamOut])
async def upcoming_exams(
    current: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """All upcoming exams for the student's department & semester."""
    r = await db.execute(
        select(Exam)
        .where(
            Exam.department_id == current.department_id,
            Exam.semester == current.semester,
            Exam.exam_date >= date.today(),
        )
        .options(selectinload(Exam.subject))
        .order_by(Exam.exam_date, Exam.start_time)
    )
    return r.scalars().all()


@router.get("/next", response_model=ExamOut)
async def next_exam(
    current: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """The single nearest upcoming exam."""
    r = await db.execute(
        select(Exam)
        .where(
            Exam.department_id == current.department_id,
            Exam.semester == current.semester,
            Exam.exam_date >= date.today(),
        )
        .options(selectinload(Exam.subject))
        .order_by(Exam.exam_date, Exam.start_time)
        .limit(1)
    )
    exam = r.scalar_one_or_none()
    if not exam:
        from fastapi import HTTPException
        raise HTTPException(404, "No upcoming exams found")
    return exam


@router.get("/seating", response_model=List[SeatingOut])
async def my_seating(
    current: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Seating allocations for the student across all exams."""
    r = await db.execute(
        select(SeatingAllocation)
        .where(SeatingAllocation.student_id == current.id)
        .options(
            selectinload(SeatingAllocation.exam).selectinload(Exam.subject)
        )
    )
    return r.scalars().all()
