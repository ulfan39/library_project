from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# --- Webhook Schemas ---

class WebhookPayload(BaseModel):
    """Incoming webhook payload from WooCommerce."""
    id: int = Field(..., description="WordPress review ID")
    product_id: int
    reviewer: str
    reviewer_email: str
    review: str
    rating: int = Field(..., ge=1, le=5)
    status: str = "hold"


# --- Moderation Verdict (from OpenAI) ---

class ModerationVerdict(BaseModel):
    spam_score: float = Field(..., ge=0.0, le=1.0)
    toxicity_score: float = Field(..., ge=0.0, le=1.0)
    policy_violation: bool = False
    reasoning: str = ""


# --- Review Schemas ---

class ReviewOut(BaseModel):
    id: int
    wordpress_review_id: int
    product_id: int
    user_id: Optional[int] = None
    rating: int
    review_text: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ReviewWithModeration(ReviewOut):
    moderation_result: Optional["ModerationResultOut"] = None


class ModerationResultOut(BaseModel):
    id: int
    spam_score: float
    toxicity_score: float
    policy_violation: bool
    reasoning: Optional[str] = None
    decision: str
    decided_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Action Schemas ---

class ActionRequest(BaseModel):
    note: Optional[str] = None


class ModerationActionOut(BaseModel):
    id: int
    review_id: int
    moderator_id: int
    action: str
    note: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- User Schemas ---

class UserOut(BaseModel):
    id: int
    wordpress_id: int
    email: str
    display_name: str
    role: str
    violation_count: int
    is_flagged: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Stats ---

class StatsOut(BaseModel):
    total_reviews: int
    pending_reviews: int
    auto_approved: int
    held_for_review: int
    rejected: int
    escalated: int
    flagged_users: int


# --- Generic ---

class MessageResponse(BaseModel):
    message: str
