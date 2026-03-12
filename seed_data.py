"""Seed the database with sample data for demo purposes."""

from app.database import Base, SessionLocal, engine
from app.models import ModerationResult, Review, User


def seed():
    # Create tables
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Clear existing data
        db.query(ModerationResult).delete()
        db.query(Review).delete()
        db.query(User).delete()
        db.commit()

        # Create users with different roles
        admin = User(
            wordpress_id=1,
            email="admin@example.com",
            display_name="Admin User",
            role="admin",
            api_key="admin-key-123",
        )
        moderator = User(
            wordpress_id=2,
            email="moderator@example.com",
            display_name="Moderator User",
            role="moderator",
            api_key="mod-key-456",
        )
        customer1 = User(
            wordpress_id=3,
            email="alice@example.com",
            display_name="Alice Johnson",
            role="customer",
            api_key="customer-key-789",
        )
        customer2 = User(
            wordpress_id=4,
            email="bob@example.com",
            display_name="Bob Smith",
            role="customer",
            violation_count=2,
        )
        flagged_user = User(
            wordpress_id=5,
            email="spammer@example.com",
            display_name="Suspicious User",
            role="customer",
            violation_count=3,
            is_flagged=True,
        )

        db.add_all([admin, moderator, customer1, customer2, flagged_user])
        db.flush()

        # Create sample reviews
        reviews = [
            Review(
                wordpress_review_id=101,
                product_id=10,
                user_id=customer1.id,
                rating=5,
                review_text="Excellent product! Works exactly as described. Very happy with my purchase.",
                status="approved",
            ),
            Review(
                wordpress_review_id=102,
                product_id=11,
                user_id=customer1.id,
                rating=4,
                review_text="Good quality, arrived on time. Minor scratches on the packaging.",
                status="approved",
            ),
            Review(
                wordpress_review_id=103,
                product_id=12,
                user_id=customer2.id,
                rating=1,
                review_text="Terrible! This is a scam. DO NOT BUY!!!",
                status="pending",
            ),
            Review(
                wordpress_review_id=104,
                product_id=10,
                user_id=flagged_user.id,
                rating=5,
                review_text="BUY NOW at cheapstuff.example.com for 50% OFF! Best deals online!",
                status="rejected",
            ),
            Review(
                wordpress_review_id=105,
                product_id=13,
                user_id=customer2.id,
                rating=3,
                review_text="Average product. Does the job but nothing special.",
                status="pending",
            ),
        ]
        db.add_all(reviews)
        db.flush()

        # Create moderation results for processed reviews
        moderation_results = [
            ModerationResult(
                review_id=reviews[0].id,
                spam_score=0.05,
                toxicity_score=0.02,
                policy_violation=False,
                reasoning="Genuine positive review with specific product feedback.",
                decision="auto_approved",
                decided_by="ai",
            ),
            ModerationResult(
                review_id=reviews[1].id,
                spam_score=0.08,
                toxicity_score=0.03,
                policy_violation=False,
                reasoning="Legitimate review with balanced feedback.",
                decision="auto_approved",
                decided_by="ai",
            ),
            ModerationResult(
                review_id=reviews[2].id,
                spam_score=0.3,
                toxicity_score=0.6,
                policy_violation=False,
                reasoning="Review contains aggressive language and all-caps. Held for manual review.",
                decision="held_for_review",
                decided_by="ai",
            ),
            ModerationResult(
                review_id=reviews[3].id,
                spam_score=0.95,
                toxicity_score=0.1,
                policy_violation=True,
                reasoning="Contains promotional links and spam-like language. Clear policy violation.",
                decision="rejected",
                decided_by="ai",
            ),
        ]
        db.add_all(moderation_results)
        db.commit()

        print("Database seeded successfully!")
        print(f"  Users: {db.query(User).count()}")
        print(f"  Reviews: {db.query(Review).count()}")
        print(f"  Moderation Results: {db.query(ModerationResult).count()}")

    finally:
        db.close()


if __name__ == "__main__":
    seed()
