"""Application configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


APP_NAME = "Simple Multi-Agent RAG Backend"
BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Environment-backed application settings."""

    llm_provider: str = Field(default="ollama", alias="LLM_PROVIDER")
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        min_length=1,
        alias="OLLAMA_BASE_URL",
    )
    ollama_chat_model: str = Field(
        default="llama3.1",
        min_length=1,
        alias="OLLAMA_CHAT_MODEL",
    )
    ollama_embedding_model: str = Field(
        default="nomic-embed-text",
        min_length=1,
        alias="OLLAMA_EMBEDDING_MODEL",
    )
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_chat_model: str = Field(
        default="gpt-4o-mini",
        min_length=1,
        alias="OPENAI_CHAT_MODEL",
    )
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        min_length=1,
        alias="OPENAI_EMBEDDING_MODEL",
    )
    pdf_url: str = Field(..., min_length=1, alias="PDF_URL")
    chroma_dir: Path = Field(
        default=BACKEND_DIR / "vector_store",
        alias="CHROMA_DIR",
    )
    details_json_path: Path = Field(
        default=BACKEND_DIR / "data" / "company_summary.json",
        alias="DETAILS_JSON_PATH",
    )
    collection_name: str = Field(
        default="financial_statement",
        min_length=1,
        alias="COLLECTION_NAME",
    )

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("llm_provider")
    @classmethod
    def normalize_provider(cls, value: str) -> str:
        provider = value.strip().lower()
        if provider not in {"ollama", "openai"}:
            raise ValueError("LLM_PROVIDER must be either 'ollama' or 'openai'.")
        return provider

    @field_validator("openai_api_key")
    @classmethod
    def blank_openai_key_is_missing(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return value

    @field_validator("chroma_dir", "details_json_path")
    @classmethod
    def resolve_backend_relative_path(cls, value: Path) -> Path:
        if value.is_absolute():
            return value
        return BACKEND_DIR / value

    @model_validator(mode="after")
    def validate_provider_requirements(self) -> "Settings":
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai.")
        return self


@lru_cache
def get_settings() -> Settings:
    """Load settings once and report missing configuration clearly."""

    try:
        return Settings()
    except ValidationError as exc:
        missing_fields = [
            ".".join(str(part) for part in error["loc"])
            for error in exc.errors()
            if error["type"] == "missing"
        ]
        if missing_fields:
            missing = ", ".join(missing_fields)
            raise RuntimeError(
                f"Missing required configuration: {missing}. "
                f"Set these values in environment variables or {BACKEND_DIR / '.env'}."
            ) from exc
        readable_errors = "; ".join(error["msg"] for error in exc.errors())
        raise RuntimeError(f"Invalid application configuration: {readable_errors}") from exc
