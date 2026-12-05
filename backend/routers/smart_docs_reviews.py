from fastapi import APIRouter, Depends, HTTPException
from typing import Literal
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services.admin_security import require_admin

from services.smart_docs.review_service import (
    get_pending_reviews,
    get_review,
    decide_review,
)


router = APIRouter(
    prefix="/smart-docs/reviews",
    tags=["Smart Docs Reviews"],
    dependencies=[Depends(require_admin)],
)


class ReviewDecision(BaseModel):
    decision: Literal["approved", "rejected"]


@router.get("")
async def list_pending_reviews(
    db: AsyncSession = Depends(get_db),
):
    reviews = await get_pending_reviews(db)

    return [
        {
            "id": review.id,
            "document_id": review.document_id,
            "filename": review.filename,
            "document_type": review.document_type,
            "status": review.status,
            "extracted_data": review.extracted_data,
        }
        for review in reviews
    ]


@router.get("/{review_id}")
async def retrieve_review(
    review_id: int,
    db: AsyncSession = Depends(get_db),
):
    review = await get_review(db, review_id)

    if review is None:
        raise HTTPException(
            status_code=404,
            detail="Review not found",
        )

    return {
        "id": review.id,
        "document_id": review.document_id,
        "filename": review.filename,
        "document_type": review.document_type,
        "status": review.status,
        "extracted_data": review.extracted_data,
        "reviewed_by": review.reviewed_by,
        "reviewed_at": review.reviewed_at,
    }


@router.post("/{review_id}/decision")
async def submit_review_decision(
    review_id: int,
    payload: ReviewDecision,
    db: AsyncSession = Depends(get_db),
):
    review = await get_review(db, review_id)

    if review is None:
        raise HTTPException(
            status_code=404,
            detail="Review not found",
        )

    if review.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="This document has already been reviewed",
        )

    updated = await decide_review(
        db=db,
        review=review,
        decision=payload.decision,
        reviewer="local_test_reviewer",
    )

    return {
        "id": updated.id,
        "document_id": updated.document_id,
        "status": updated.status,
        "reviewed_by": updated.reviewed_by,
        "reviewed_at": updated.reviewed_at,
        "message": "Review decision saved. No operational database records were inserted.",
    }