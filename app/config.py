from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # OpenAI
    openai_api_key: str = "sk-test-key"
    openai_model: str = "gpt-4o-mini"

    # WordPress / WooCommerce
    wordpress_url: str = "https://example.com"
    wordpress_user: str = "admin"
    wordpress_app_password: str = "password"

    # Webhook verification
    webhook_secret: str = "secret"

    # Database
    database_url: str = "sqlite:///./moderation.db"

    # WordPress mock mode for local dev
    mock_wordpress: bool = True

    # Moderation thresholds
    auto_approve_threshold: float = 0.3
    auto_reject_threshold: float = 0.8
    violation_escalation_count: int = 3

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
