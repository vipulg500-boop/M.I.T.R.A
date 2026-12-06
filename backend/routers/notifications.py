from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from database import get_db
from models import Notification
from schemas import NotificationCreate, NotificationOut
from services.admin_security import require_admin

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationOut])
async def get_notifications(db: AsyncSession = Depends(get_db)):
    r = await db.execute(
        select(Notification)
        .order_by(Notification.sent_at.desc())
        .limit(20)
    )
    return r.scalars().all()


@router.post(
    "",
    response_model=NotificationOut,
    status_code=201,
    dependencies=[Depends(require_admin)]
)
async def send_notification(
    data: NotificationCreate,
    db: AsyncSession = Depends(get_db),
):
    notif = Notification(**data.model_dump())
    db.add(notif)
    await db.commit()
    await db.refresh(notif)
    return notif
