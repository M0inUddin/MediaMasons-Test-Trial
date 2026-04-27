import base64
import json
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "local"
    app_name: str = "book-generation-system"
    app_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    jwt_secret_key: str = Field(..., min_length=32)
    jwt_algorithm: str = "HS256"
    jwt_access_token_minutes: int = Field(default=60, ge=1)
    auth_registration_key: str = Field(..., min_length=16)

    openai_api_key: str = Field(..., min_length=1)
    openai_model: str = "gpt-5.5"
    openai_max_output_tokens: int = 60000
    openai_reasoning_effort: str = "low"
    openai_web_search_enabled: bool = True

    supabase_url: str = Field(..., min_length=1)
    supabase_service_role_key: str = Field(..., min_length=1)
    supabase_storage_bucket: str = "book-outputs"

    input_excel_path: Path = Path("inputs/book_generation_requests.xlsx")
    input_excel_max_bytes: int = Field(default=5_000_000, ge=1)
    output_dir: Path = Path("outputs")
    default_output_formats: str = "docx,pdf,txt"

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_from_name: str = "Book Generation Bot"
    editor_notification_email: str | None = None
    smtp_use_tls: bool = True

    teams_webhook_url: str | None = None

    @field_validator("supabase_service_role_key")
    @classmethod
    def validate_supabase_service_role_key(cls, value: str) -> str:
        key = value.strip()
        if key.startswith("sb_secret_"):
            return key
        if key.startswith("sb_publishable_"):
            raise ValueError(
                "SUPABASE_SERVICE_ROLE_KEY must be an sb_secret_ key or legacy service_role JWT, not an sb_publishable_ key."
            )
        if key.startswith("eyJ"):
            role = cls._decode_supabase_jwt_role(key)
            if role != "service_role":
                raise ValueError(
                    "SUPABASE_SERVICE_ROLE_KEY must be a legacy service_role JWT; the configured JWT is not service_role."
                )
        return key

    @staticmethod
    def _decode_supabase_jwt_role(token: str) -> str | None:
        try:
            payload = token.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            decoded = base64.urlsafe_b64decode(payload.encode("ascii"))
            claims = json.loads(decoded)
        except Exception:
            return None
        role = claims.get("role")
        return role if isinstance(role, str) else None

    @property
    def output_formats(self) -> list[str]:
        return [
            item.strip().lower()
            for item in self.default_output_formats.split(",")
            if item.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
