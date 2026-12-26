"""Gemini REST helper for generating sleep auto-replies (uses installed httpx)."""

import logging
import os
from typing import Optional, Tuple

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_SYSTEM_PROMPT = (
    "You are William's WhatsApp assistant replying while he is asleep. "
    "Keep replies brief (1-3 short sentences), polite, and natural. "
    "Let the sender know William is currently asleep and will reply when he is up, "
    "and do not invent promises, schedules, or personal facts."
)


async def generate_ai_reply(
    incoming_text: Optional[str],
    fallback_text: str,
) -> Tuple[str, str]:
    """Return (reply_text, source) where source is 'gemini' or a fallback reason."""
    if not incoming_text or not incoming_text.strip():
        return fallback_text, "fallback:non_text"

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()
    if not api_key or api_key.startswith("PASTE_"):
        logger.info("GEMINI_API_KEY not configured; using fallback sleep reply")
        return fallback_text, "fallback:no_api_key"
    if not model or model.startswith("PASTE_"):
        logger.info("GEMINI_MODEL not configured; using fallback sleep reply")
        return fallback_text, "fallback:no_model"

    system_prompt = os.getenv("AI_SYSTEM_PROMPT", "").strip() or DEFAULT_SYSTEM_PROMPT
    url = f"{GEMINI_API_BASE}/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": incoming_text.strip()}]}],
        "generationConfig": {
            "maxOutputTokens": 180,
            "temperature": 0.6,
        },
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(url, json=payload, headers=headers)
        if response.status_code >= 400:
            logger.warning(
                "Gemini API error status=%s body=%s; using fallback reply",
                response.status_code,
                response.text[:300],
            )
            return fallback_text, f"fallback:http_{response.status_code}"

        data = response.json()
        candidates = data.get("candidates") or []
        if not candidates:
            logger.warning("Gemini returned no candidates; using fallback reply")
            return fallback_text, "fallback:empty"

        parts = (candidates[0].get("content") or {}).get("parts") or []
        reply = "".join(
            p.get("text", "")
            for p in parts
            if isinstance(p, dict) and not p.get("thought")
        ).strip()
        if not reply:
            logger.warning("Gemini returned blank text; using fallback reply")
            return fallback_text, "fallback:blank"

        return reply, "gemini"
    except Exception as exc:
        logger.warning("Gemini call failed (%s); using fallback reply", exc)
        return fallback_text, "fallback:exception"
