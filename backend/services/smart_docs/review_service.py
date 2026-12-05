from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import SmartDocReview


async def create_review(
    db: AsyncSession,
    document_id: str,
    filename: str,
    document_type: str,
    extracted_data: dict,
):
    review = SmartDocReview(
        document_id=document_id,
        filename=filename,
        document_type=document_type,
        extracted_data=extracted_data,
        status="pending",
    )

    db.add(review)

    await db.commit()
    await db.refresh(review)

    return review


async def get_pending_reviews(db: AsyncSession):
    result = await db.execute(
        select(SmartDocReview)
        .where(SmartDocReview.status == "pending")
        .order_by(SmartDocReview.created_at.desc())
    )

    return result.scalars().all()


async def get_review(
    db: AsyncSession,
    review_id: int,
):
    result = await db.execute(
        select(SmartDocReview)
        .where(SmartDocReview.id == review_id)
    )

    return result.scalar_one_or_none()


async def decide_review(
    db: AsyncSession,
    review: SmartDocReview,
    decision: str,
    reviewer: str,
):
    review.status = decision
    review.reviewed_by = reviewer
    review.reviewed_at = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    await db.commit()
    await db.refresh(review)

    return review