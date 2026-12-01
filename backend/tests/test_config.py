import pytest
from pydantic import ValidationError

from app.config import Settings


def test_hosted_llm_requires_all_explicit_settings():
    with pytest.raises(ValidationError, match="must be configured together"):
        Settings(llm_base_url="https://llm.example")


def test_normalizes_neon_postgres_url_for_psycopg_three():
    settings = Settings(database_url="postgresql://user:pass@host/db?sslmode=require")

    assert settings.database_url == "postgresql+psycopg://user:pass@host/db?sslmode=require"
