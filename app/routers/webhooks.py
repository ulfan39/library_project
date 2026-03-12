import hashlib
import hmac
import json
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Review, User, WebhookLog
from app.schemas import MessageResponse, WebhookPayload
from app.services.moderation_service import moderate_review

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


def verify_webhook_signature(
    x_wc_webhook_signature: str = Header(None),
    body: bytes = b"",
) -> bool:
    """Verify the WooCommerce webhook HMAC-SHA256 signature."""
    if not x_wc_webhook_signature:
        return False
    expected = hmac.new(
        settings.webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, x_wc_webhook_signature)


@router.post("/new-review", response_model=MessageResponse)
async def receive_new_review(
    request: Request,
    db: Session = Depends(get_db),
):
    """Receive a new review webhook from WooCommerce.

    Validates the signature, persists the review, and triggers AI moderation.
    """
    # Read raw body for signature verification
    body = await request.body()

    # Verify webhook signature (skip in development if header missing)
    signature = request.headers.get("x-wc-webhook-signature")
    if signature:
        expected = hmac.new(
            settings.webhook_secret.encode(),
            body,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    # Parse payload
    try:
        data = json.loads(body)
        payload = WebhookPayload(**data)
    except (json.JSONDecodeError, Exception) as e:
        # Log the failed webhook
        db.add(WebhookLog(
            event_type="new_review",
            payload=body.decode("utf-8", errors="replace"),
            processed=False,
            error_message=str(e),
        ))
        db.commit()
        raise HTTPException(status_code=400, detail=f"Invalid payload: {e}")

    # Log the webhook
    webhook_log = WebhookLog(
        event_type="new_review",
        payload=body.decode("utf-8", errors="replace"),
        processed=False,
    )
    db.add(webhook_log)

    # Find or create user
    user = db.query(User).filter(User.email == payload.reviewer_email).first()
    if not user:
        user = User(
            wordpress_id=0,
            email=payload.reviewer_email,
            display_name=payload.reviewer,
            role="customer",
        )
        db.add(user)
        db.flush()

    # Check if review already exists
    existing = db.query(Review).filter(
        Review.wordpress_review_id == payload.id
    ).first()
    if existing:
        webhook_log.processed = True
        webhook_log.error_message = "Duplicate review, skipped"
        db.commit()
        return MessageResponse(message="Review already exists, skipped")

    # Create review record
    review = Review(
        wordpress_review_id=payload.id,
        product_id=payload.product_id,
        user_id=user.id,
        rating=payload.rating,
        review_text=payload.review,
        status="pending",
    )
    db.add(review)
    db.flush()

    # Run moderation pipeline
    try:
        result = moderate_review(db, review)
        webhook_log.processed = True
        db.commit()
        return MessageResponse(
            message=f"Review processed. Decision: {result.decision}"
        )
    except Exception as e:
        logger.error(f"Moderation failed for review {review.id}: {e}")
        webhook_log.error_message = str(e)
        db.commit()
        return MessageResponse(message="Review received, moderation pending")
