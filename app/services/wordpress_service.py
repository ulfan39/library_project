import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Map internal status to WordPress review status
STATUS_MAP = {
    "approved": "approved",
    "auto_approved": "approved",
    "held_for_review": "hold",
    "rejected": "trash",
    "escalated": "hold",
    "pending": "hold",
}


async def update_review_status(wordpress_review_id: int, status: str) -> bool:
    """Update a review's status on WordPress via the WooCommerce REST API.

    In mock mode, logs the action instead of making a real API call.
    """
    wp_status = STATUS_MAP.get(status, "hold")

    if settings.mock_wordpress:
        logger.info(
            f"[MOCK] Would update WordPress review {wordpress_review_id} "
            f"to status '{wp_status}'"
        )
        return True

    url = (
        f"{settings.wordpress_url}/wp-json/wc/v3"
        f"/products/reviews/{wordpress_review_id}"
    )

    try:
        async with httpx.AsyncClient() as client:
            response = await client.put(
                url,
                json={"status": wp_status},
                auth=(settings.wordpress_user, settings.wordpress_app_password),
                timeout=10.0,
            )
            response.raise_for_status()
            logger.info(
                f"Updated WordPress review {wordpress_review_id} to '{wp_status}'"
            )
            return True
    except httpx.HTTPError as e:
        logger.error(f"Failed to update WordPress review {wordpress_review_id}: {e}")
        return False


async def get_review(wordpress_review_id: int) -> dict | None:
    """Fetch a review from WordPress by its ID."""
    if settings.mock_wordpress:
        logger.info(f"[MOCK] Would fetch WordPress review {wordpress_review_id}")
        return {"id": wordpress_review_id, "status": "hold"}

    url = (
        f"{settings.wordpress_url}/wp-json/wc/v3"
        f"/products/reviews/{wordpress_review_id}"
    )

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                auth=(settings.wordpress_user, settings.wordpress_app_password),
                timeout=10.0,
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as e:
        logger.error(f"Failed to fetch WordPress review {wordpress_review_id}: {e}")
        return None
