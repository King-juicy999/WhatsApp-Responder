"""Environment configuration for the WhatsApp Responder."""

from typing import Any, List

from pydantic import BaseModel, ConfigDict, field_validator
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseModel):
    """Typed environment configuration for the WhatsApp responder."""

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    graph_api_version: str = "v18.0"
    whatsapp_phone_number_id: str = "test_phone_id"
    whatsapp_access_token: str = "test_token"
    meta_app_secret: str = "test_secret"
    timezone: str = "Africa/Lagos"
    sleep_start_hour: int = 23
    sleep_end_hour: int = 7
    auto_reply_enabled: bool = True
    cooldown_hours: int = 8
    bypass_keywords: List[str] = ["URGENT", "EMERGENCY", "CALL"]
    whitelist_numbers: List[str] = []
    db_path: str = "db.sqlite3"
    host: str = "0.0.0.0"
    port: int = 8000

    @field_validator("sleep_start_hour", "sleep_end_hour", mode="before")
    @classmethod
    def clamp_hour(cls, v: Any) -> int:
        return max(0, min(23, int(v)))

    @field_validator("cooldown_hours", mode="before")
    @classmethod
    def clamp_cooldown(cls, v: Any) -> int:
        return max(1, min(24, int(v)))


settings = Settings()