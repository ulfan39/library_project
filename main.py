import logging

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import admin, reviews, webhooks

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

# Create FastAPI application
app = FastAPI(
    title="E-commerce Review Moderation System",
    description=(
        "AI-powered middleware for moderating WooCommerce product reviews. "
        "Integrates WordPress/WooCommerce with OpenAI for automated content moderation."
    ),
    version="1.0.0",
)

# Create database tables on startup
Base.metadata.create_all(bind=engine)

# Include routers
app.include_router(webhooks.router)
app.include_router(reviews.router)
app.include_router(admin.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint."""
    return {"status": "ok"}
