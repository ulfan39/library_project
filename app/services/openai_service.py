import json
import logging

from openai import OpenAI

from app.config import settings
from app.schemas import ModerationVerdict

logger = logging.getLogger(__name__)

client = OpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """You are a content moderation assistant for an e-commerce platform.
Analyze the following product review and return a JSON object with exactly these fields:

- spam_score: float between 0.0 and 1.0 (0 = not spam, 1 = definitely spam)
- toxicity_score: float between 0.0 and 1.0 (0 = not toxic, 1 = very toxic)
- policy_violation: boolean (true if the review violates e-commerce policies like fake reviews, competitor sabotage, or inappropriate content)
- reasoning: string explaining your analysis

Consider these factors:
- Spam indicators: excessive links, promotional language, irrelevant content, repeated text
- Toxicity indicators: hate speech, personal attacks, profanity, threats
- Policy violations: fake reviews, competitor defamation, disclosure of personal info, illegal content

Return ONLY valid JSON, no additional text."""


def analyze_review(review_text: str, rating: int) -> ModerationVerdict:
    """Send a review to OpenAI for moderation analysis.

    Returns a ModerationVerdict with scores and reasoning.
    Falls back to a conservative verdict if the API call fails.
    """
    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"Review text: \"{review_text}\"\n"
                        f"Star rating: {rating}/5\n\n"
                        "Analyze this review and return the JSON moderation verdict."
                    ),
                },
            ],
            temperature=0.1,
            max_tokens=500,
        )

        content = response.choices[0].message.content
        data = json.loads(content)
        return ModerationVerdict(**data)

    except Exception as e:
        logger.error(f"OpenAI moderation failed: {e}")
        # Fail-safe: hold for human review
        return ModerationVerdict(
            spam_score=0.5,
            toxicity_score=0.5,
            policy_violation=False,
            reasoning=f"AI analysis unavailable ({type(e).__name__}). Held for manual review.",
        )
