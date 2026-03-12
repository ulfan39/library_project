from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    wordpress_id = Column(Integer, unique=True, nullable=False)
    email = Column(String, nullable=False)
    display_name = Column(String, nullable=False)
    role = Column(String, nullable=False, default="customer")  # customer | moderator | admin
    api_key = Column(String, unique=True, nullable=True)
    violation_count = Column(Integer, default=0)
    is_flagged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

    reviews = relationship("Review", back_populates="user")
    moderation_actions = relationship("ModerationAction", back_populates="moderator")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    wordpress_review_id = Column(Integer, unique=True, nullable=False)
    product_id = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    rating = Column(Integer, nullable=False)
    review_text = Column(Text, nullable=False)
    status = Column(String, default="pending")  # pending | approved | rejected | escalated
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, onupdate=utcnow)

    user = relationship("User", back_populates="reviews")
    moderation_result = relationship("ModerationResult", back_populates="review", uselist=False)
    moderation_actions = relationship("ModerationAction", back_populates="review")


class ModerationResult(Base):
    __tablename__ = "moderation_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    review_id = Column(Integer, ForeignKey("reviews.id"), unique=True, nullable=False)
    spam_score = Column(Float, nullable=False)
    toxicity_score = Column(Float, nullable=False)
    policy_violation = Column(Boolean, default=False)
    reasoning = Column(Text)
    decision = Column(String, nullable=False)  # auto_approved | held_for_review | rejected | escalated
    decided_by = Column(String, default="ai")  # ai | moderator | admin
    created_at = Column(DateTime, default=utcnow)

    review = relationship("Review", back_populates="moderation_result")


class ModerationAction(Base):
    __tablename__ = "moderation_actions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    review_id = Column(Integer, ForeignKey("reviews.id"), nullable=False)
    moderator_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String, nullable=False)  # approved | rejected | escalated
    note = Column(Text)
    created_at = Column(DateTime, default=utcnow)

    review = relationship("Review", back_populates="moderation_actions")
    moderator = relationship("User", back_populates="moderation_actions")


class WebhookLog(Base):
    __tablename__ = "webhook_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String, nullable=False)
    payload = Column(Text, nullable=False)
    processed = Column(Boolean, default=False)
    error_message = Column(Text)
    created_at = Column(DateTime, default=utcnow)
