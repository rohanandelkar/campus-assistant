from __future__ import annotations

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://campus:change-me@localhost:5432/campus"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    retrieval_limit: int = Field(default=5, ge=1, le=100)
    min_similarity: float = Field(default=0.30, ge=-1, le=1)
    cors_origins: str = "http://localhost:3000"
    ingest_api_key: str | None = None
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url", mode="before")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix):]
        return value

    @model_validator(mode="after")
    def validate_llm_configuration(self) -> Settings:
        llm_settings = (self.llm_base_url, self.llm_api_key, self.llm_model)
        if any(llm_settings) and not all(llm_settings):
            raise ValueError("LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL must be configured together.")
        return self


settings = Settings()
