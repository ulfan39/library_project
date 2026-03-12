from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ModerationAction, ModerationResult, Review, User
from app.routers.reviews import require_role
from app.schemas import ModerationActionOut, StatsOut, UserOut

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/flagged-users", response_model=list[UserOut])
def list_flagged_users(
    user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """List all flagged users (users with repeated violations)."""
    users = db.query(User).filter(User.is_flagged == True).all()  # noqa: E712
    return users


@router.get("/stats", response_model=StatsOut)
def get_stats(
    user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Get moderation dashboard statistics."""
    total = db.query(Review).count()
    pending = db.query(Review).filter(Review.status == "pending").count()
    approved = db.query(ModerationResult).filter(
        ModerationResult.decision == "auto_approved"
    ).count()
    held = db.query(ModerationResult).filter(
        ModerationResult.decision == "held_for_review"
    ).count()
    rejected = db.query(ModerationResult).filter(
        ModerationResult.decision == "rejected"
    ).count()
    escalated = db.query(ModerationResult).filter(
        ModerationResult.decision == "escalated"
    ).count()
    flagged = db.query(User).filter(User.is_flagged == True).count()  # noqa: E712

    return StatsOut(
        total_reviews=total,
        pending_reviews=pending,
        auto_approved=approved,
        held_for_review=held,
        rejected=rejected,
        escalated=escalated,
        flagged_users=flagged,
    )


@router.get("/moderation-log", response_model=list[ModerationActionOut])
def get_moderation_log(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Get the full audit trail of human moderation actions."""
    actions = (
        db.query(ModerationAction)
        .order_by(ModerationAction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return actions
