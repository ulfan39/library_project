"""Integration tests for API endpoints."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.models import ModerationResult, Review, User
from main import app

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite:///./test_moderation.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """Create tables before each test, drop after."""
    Base.metadata.create_all(bind=engine)
    # Seed a moderator and admin user
    db = TestSession()
    mod = User(
        wordpress_id=1,
        email="mod@test.com",
        display_name="Test Mod",
        role="moderator",
        api_key="test-mod-key",
    )
    admin = User(
        wordpress_id=2,
        email="admin@test.com",
        display_name="Test Admin",
        role="admin",
        api_key="test-admin-key",
    )
    db.add_all([mod, admin])
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


class TestHealthCheck:
    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestReviewEndpoints:
    def test_list_reviews_unauthorized(self):
        response = client.get("/reviews/")
        assert response.status_code == 422  # Missing header

    def test_list_reviews_invalid_key(self):
        response = client.get("/reviews/", headers={"x-api-key": "bad-key"})
        assert response.status_code == 401

    def test_list_reviews_as_moderator(self):
        response = client.get("/reviews/", headers={"x-api-key": "test-mod-key"})
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_get_review_not_found(self):
        response = client.get("/reviews/999", headers={"x-api-key": "test-mod-key"})
        assert response.status_code == 404

    def test_approve_review(self):
        # Create a review first
        db = TestSession()
        user = db.query(User).filter(User.api_key == "test-mod-key").first()
        review = Review(
            wordpress_review_id=200,
            product_id=1,
            user_id=user.id,
            rating=4,
            review_text="Good product",
            status="pending",
        )
        db.add(review)
        db.commit()
        review_id = review.id
        db.close()

        response = client.post(
            f"/reviews/{review_id}/approve",
            headers={"x-api-key": "test-mod-key"},
            json={"note": "Looks good"},
        )
        assert response.status_code == 200
        assert "approved" in response.json()["message"]


class TestAdminEndpoints:
    def test_stats_as_moderator_forbidden(self):
        response = client.get("/admin/stats", headers={"x-api-key": "test-mod-key"})
        assert response.status_code == 403

    def test_stats_as_admin(self):
        response = client.get("/admin/stats", headers={"x-api-key": "test-admin-key"})
        assert response.status_code == 200
        data = response.json()
        assert "total_reviews" in data
        assert "flagged_users" in data

    def test_flagged_users(self):
        response = client.get(
            "/admin/flagged-users", headers={"x-api-key": "test-admin-key"}
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_moderation_log(self):
        response = client.get(
            "/admin/moderation-log", headers={"x-api-key": "test-admin-key"}
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestWebhook:
    def test_webhook_invalid_payload(self):
        response = client.post(
            "/webhooks/new-review",
            content=b"not json",
        )
        assert response.status_code == 400
