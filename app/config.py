"""Environment configuration for the WhatsApp Responder."""

import os
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field

load_dotenv()


def _env_list(name: str, default: List[str]) -> List[str]:
    raw = os.getenv(name)
    if raw is None:
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def _env_bool(name: str, default: bool = True) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int, min_val: int = None, max_val: int = None) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    val = int(raw)
    if min_val is not None and max_val is not None:
        val = max(min_val, min(max_val, val))
    elif min_val is not None:
        val = max(min_val, val)
    elif max_val is not None:
        val = min(max_val, val)
    return val


class Settings(BaseModel):
    """Typed environment configuration for the WhatsApp responder."""

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
    )

    graph_api_version: str = Field(
        default_factory=lambda: os.getenv("GRAPH_API_VERSION") or "v18.0"
    )
    whatsapp_phone_number_id: str = Field(
        default_factory=lambda: os.getenv("WHATSAPP_PHONE_NUMBER_ID") or "test_phone_id"
    )
    whatsapp_access_token: str = Field(
        default_factory=lambda: os.getenv("WHATSAPP_ACCESS_TOKEN") or "test_token"
    )
    meta_app_secret: str = Field(
        default_factory=lambda: os.getenv("META_APP_SECRET") or "test_secret"
    )
    webhook_verify_token: str = Field(
        default_factory=lambda: os.getenv("WEBHOOK_VERIFY_TOKEN") or ""
    )
    timezone: str = Field(
        default_factory=lambda: os.getenv("TIMEZONE") or "Africa/Lagos"
    )
    sleep_start_hour: int = Field(
        default_factory=lambda: _env_int("SLEEP_START_HOUR", 23, 0, 23)
    )
    sleep_end_hour: int = Field(
        default_factory=lambda: _env_int("SLEEP_END_HOUR", 7, 0, 23)
    )
    auto_reply_enabled: bool = Field(
        default_factory=lambda: _env_bool("AUTO_REPLY_ENABLED", True)
    )
    cooldown_hours: int = Field(
        default_factory=lambda: _env_int("COOLDOWN_HOURS", 8, 1, 24)
    )
    bypass_keywords: List[str] = Field(
        default_factory=lambda: _env_list("BYPASS_KEYWORDS", ["URGENT", "EMERGENCY", "CALL"])
    )
    whitelist_numbers: List[str] = Field(
        default_factory=lambda: _env_list("WHITELIST_NUMBERS", [])
    )
    db_path: str = Field(
        default_factory=lambda: os.getenv("DB_PATH") or "db.sqlite3"
    )
    host: str = Field(
        default_factory=lambda: os.getenv("HOST") or "0.0.0.0"
    )
    port: int = Field(
        default_factory=lambda: _env_int("PORT", 8000)
    )


settings = Settings()