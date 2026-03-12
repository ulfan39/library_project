import logging

from sqlalchemy.orm import Session

from app.config import settings
from app.models import ModerationResult, Review, User
from app.schemas import ModerationVerdict
from app.services import openai_service, wordpress_service

logger = logging.getLogger(__name__)


def moderate_review(db: Session, review: Review) -> ModerationResult:
    """Run the full moderation pipeline on a review.

    1. Call OpenAI for AI analysis
    2. Apply threshold-based decision logic
    3. Handle user violation escalation
    4. Persist the result and update WordPress
    """
    # Step 1: Get AI verdict
    verdict = openai_service.analyze_review(review.review_text, review.rating)

    # Step 2: Apply decision logic
    decision = _make_decision(verdict)

    # Step 3: Handle escalation for repeat violators
    if decision == "rejected" and review.user_id:
        decision = _check_escalation(db, review.user_id, decision)

    # Step 4: Persist moderation result
    moderation_result = ModerationResult(
        review_id=review.id,
        spam_score=verdict.spam_score,
        toxicity_score=verdict.toxicity_score,
        policy_violation=verdict.policy_violation,
        reasoning=verdict.reasoning,
        decision=decision,
        decided_by="ai",
    )
    db.add(moderation_result)

    # Update review status
    status_map = {
        "auto_approved": "approved",
        "held_for_review": "pending",
        "rejected": "rejected",
        "escalated": "escalated",
    }
    review.status = status_map.get(decision, "pending")
    db.commit()
    db.refresh(moderation_result)

    logger.info(
        f"Review {review.id} moderated: decision={decision}, "
        f"spam={verdict.spam_score:.2f}, toxicity={verdict.toxicity_score:.2f}"
    )

    return moderation_result


def _make_decision(verdict: ModerationVerdict) -> str:
    """Apply threshold logic to determine the moderation decision."""
    if (
        verdict.spam_score < settings.auto_approve_threshold
        and verdict.toxicity_score < settings.auto_approve_threshold
        and not verdict.policy_violation
    ):
        return "auto_approved"

    if (
        verdict.spam_score > settings.auto_reject_threshold
        or verdict.toxicity_score > settings.auto_reject_threshold
    ):
        return "rejected"

    return "held_for_review"


def _check_escalation(db: Session, user_id: int, current_decision: str) -> str:
    """Check if the user should be escalated based on violation history."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return current_decision

    user.violation_count += 1

    if user.violation_count >= settings.violation_escalation_count:
        user.is_flagged = True
        logger.warning(
            f"User {user.id} ({user.display_name}) flagged after "
            f"{user.violation_count} violations"
        )
        return "escalated"

    return current_decision
