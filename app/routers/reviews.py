import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Header, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ModerationAction, Review, User
from app.schemas import (
    ActionRequest,
    MessageResponse,
    ModerationActionOut,
    ReviewOut,
    ReviewWithModeration,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reviews", tags=["Reviews"])


def get_current_user(
    x_api_key: str = Header(..., description="API key for authentication"),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate user via API key header."""
    user = db.query(User).filter(User.api_key == x_api_key).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return user


def require_role(*roles: str):
    """Dependency factory that checks if the current user has one of the required roles."""
    def checker(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Requires role: {', '.join(roles)}",
            )
        return user
    return checker


@router.get("/", response_model=list[ReviewOut])
def list_reviews(
    status: Optional[str] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(require_role("moderator", "admin")),
    db: Session = Depends(get_db),
):
    """List reviews with optional status filter. Accessible by moderators and admins."""
    query = db.query(Review)
    if status:
        query = query.filter(Review.status == status)
    query = query.order_by(Review.created_at.desc())
    reviews = query.offset((page - 1) * page_size).limit(page_size).all()
    return reviews


@router.get("/{review_id}", response_model=ReviewWithModeration)
def get_review(
    review_id: int,
    user: User = Depends(require_role("moderator", "admin")),
    db: Session = Depends(get_db),
):
    """Get a single review with its moderation result."""
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    return review


@router.post("/{review_id}/approve", response_model=MessageResponse)
def approve_review(
    review_id: int,
    body: ActionRequest = ActionRequest(),
    user: User = Depends(require_role("moderator", "admin")),
    db: Session = Depends(get_db),
):
    """Manually approve a review."""
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    review.status = "approved"
    if review.moderation_result:
        review.moderation_result.decision = "auto_approved"
        review.moderation_result.decided_by = user.role

    action = ModerationAction(
        review_id=review.id,
        moderator_id=user.id,
        action="approved",
        note=body.note,
    )
    db.add(action)
    db.commit()

    logger.info(f"Review {review_id} approved by {user.display_name}")
    return MessageResponse(message=f"Review {review_id} approved")


@router.post("/{review_id}/reject", response_model=MessageResponse)
def reject_review(
    review_id: int,
    body: ActionRequest = ActionRequest(),
    user: User = Depends(require_role("moderator", "admin")),
    db: Session = Depends(get_db),
):
    """Manually reject a review."""
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    review.status = "rejected"
    if review.moderation_result:
        review.moderation_result.decision = "rejected"
        review.moderation_result.decided_by = user.role

    action = ModerationAction(
        review_id=review.id,
        moderator_id=user.id,
        action="rejected",
        note=body.note,
    )
    db.add(action)
    db.commit()

    logger.info(f"Review {review_id} rejected by {user.display_name}")
    return MessageResponse(message=f"Review {review_id} rejected")


@router.post("/{review_id}/escalate", response_model=MessageResponse)
def escalate_review(
    review_id: int,
    body: ActionRequest = ActionRequest(),
    user: User = Depends(require_role("moderator")),
    db: Session = Depends(get_db),
):
    """Escalate a review to admin for further action."""
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    review.status = "escalated"
    if review.moderation_result:
        review.moderation_result.decision = "escalated"
        review.moderation_result.decided_by = user.role

    action = ModerationAction(
        review_id=review.id,
        moderator_id=user.id,
        action="escalated",
        note=body.note,
    )
    db.add(action)
    db.commit()

    logger.info(f"Review {review_id} escalated by {user.display_name}")
    return MessageResponse(message=f"Review {review_id} escalated to admin")
