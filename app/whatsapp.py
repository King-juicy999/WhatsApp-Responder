import hmac
import hashlib
import logging
import re
from typing import Optional, Dict, Any, List, Tuple

import httpx
from fastapi import Request

from .config import settings

logger = logging.getLogger(__name__)

GRAPH_BASE_URL = "https://graph.facebook.com"


async def verify_signature(request: Request, secret: str) -> bool:
    """Verify the X-Hub-Signature-256 header using HMAC-SHA256."""
    signature = request.headers.get("X-Hub-Signature-256")
    if not signature:
        return False

    if not signature.startswith("sha256="):
        return False

    signature_hash = signature.split("=", 1)[1]
    body = await request.body()

    computed = hmac.new(
        secret.encode("utf-8"), body, hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(computed, signature_hash)


async def send_reply(
    to_number: str,
    message_text: str,
    phone_number_id: str,
    access_token: str,
    graph_api_version: str,
) -> Dict[str, Any]:
    """Send an async reply via the Meta Graph API."""
    url = f"{GRAPH_BASE_URL}/{graph_api_version}/{phone_number_id}/messages"

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": message_text},
    }

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers)

    logger.info(
        "Graph API reply sent: to=%s status=%s",
        to_number,
        response.status_code,
    )

    return {
        "status_code": response.status_code,
        "success": response.status_code < 400,
    }


def parse_sleep_hours(
    timezone_str: str,
    sleep_start_hour: int,
    sleep_end_hour: int,
) -> Tuple[bool, str]:
    """Determine if it's currently within sleep hours.

    Returns (is_sleep_time, local_time_str).
    Handles overnight ranges (e.g., 23:00-07:00) and same-day ranges.
    """
    from zoneinfo import ZoneInfo
    from datetime import datetime

    tz = ZoneInfo(timezone_str)
    now_local = datetime.now(tz)
    current_hour = now_local.hour

    if sleep_start_hour <= sleep_end_hour:
        is_sleep = sleep_start_hour <= current_hour < sleep_end_hour
    else:
        is_sleep = current_hour >= sleep_start_hour or current_hour < sleep_end_hour

    time_str = now_local.strftime("%H:%M:%S")
    return is_sleep, time_str


def is_group_or_broadcast(
    message: Dict[str, Any],
) -> Tuple[bool, Optional[str]]:
    """Check if a message is from a group or broadcast list.

    Returns (is_group, sender_id).
    """
    sender_id = message.get("from")

    if not sender_id:
        return False, None

    if "@g.us" in sender_id.lower() or "@broadcast" in sender_id.lower():
        return True, sender_id

    if message.get("type") == "status":
        return True, sender_id

    return False, sender_id


def extract_message_text(message: Dict[str, Any]) -> Optional[str]:
    """Safely extract text from a WhatsApp message, handling non-text messages gracefully."""
    msg_type = message.get("type")

    if msg_type == "text":
        text_obj = message.get("text")
        if isinstance(text_obj, dict):
            body = text_obj.get("body")
            return body if isinstance(body, str) else None
        if isinstance(text_obj, str):
            return text_obj

    return None


def check_bypass_keywords(
    text: Optional[str], bypass_keywords: List[str]
) -> Tuple[bool, bool]:
    """Check if message text contains bypass keywords.

    Returns (should_bypass, has_keyword).
    """
    if not text:
        return False, False

    text_upper = text.upper()
    for keyword in bypass_keywords:
        kw = keyword.strip().upper()
        if not kw:
            continue
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, text_upper):
            return True, True

    return False, False


def check_whitelist(
    sender_id: str, whitelist_numbers: List[str]
) -> bool:
    """Check if the sender is on the whitelist.

    Returns True if the sender should be whitelisted (no auto-reply).
    """
    if not whitelist_numbers:
        return False

    normalized_sender = sender_id.replace("+", "").replace("@g.us", "").strip()

    for whitelisted in whitelist_numbers:
        if normalized_sender == whitelisted.strip():
            return True

    return False