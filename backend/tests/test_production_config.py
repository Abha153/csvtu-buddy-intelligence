import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_default_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(
            ENV="production",
            JWT_SECRET_KEY="change-this-to-a-long-random-secret-in-production",
            CORS_ORIGINS="https://example.com",
        )


def test_production_accepts_replaced_jwt_secret():
    settings = Settings(
        ENV="production",
        JWT_SECRET_KEY="a" * 64,
        CORS_ORIGINS="https://example.com",
    )
    assert settings.ENV == "production"
