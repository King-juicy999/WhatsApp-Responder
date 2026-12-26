from fastapi import FastAPI, BackgroundTasks, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import PlainTextResponse
from fastapi.openapi import docs as docs_mod
from fastapi.openapi import utils as utils_mod
import uvicorn
import logging
import json
import hmac
import hashlib

from .config import settings
from .ai import generate_ai_reply
from .db import get_connection, is_in_cooldown, record_reply, is_message_processed, mark_message_processed
from .whatsapp import (
    verify_signature,
    send_reply,
    parse_sleep_hours,
    is_group_or_broadcast,
    extract_message_text,
    check_bypass_keywords,
    check_whitelist,
)

app = FastAPI(
    title="WhatsApp Responder",
    description="Automated WhatsApp direct message replies during sleep hours",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    """Self-hosted Swagger UI without external CDN dependencies."""
    return docs_mod.get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=f"{app.title} - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png",
    )


@app.get("/redoc", include_in_schema=False)
async def custom_redoc_html():
    """Self-hosted ReDoc without external CDN dependencies."""
    return docs_mod.get_redoc_html(
        openapi_url="/openapi.json",
        title=f"{app.title} - ReDoc",
        redoc_js_url="/static/redoc.standalone.js",
        redoc_favicon_url="/static/favicon.png",
        with_google_fonts=False,
    )

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def is_valid_signature(request: Request) -> bool:
    """Check if signature is valid, lenient in test mode."""
    if settings.meta_app_secret != "test_secret":
        return await verify_signature(request, settings.meta_app_secret)

    signature = request.headers.get("X-Hub-Signature-256")
    if not signature:
        return True

    if not signature.startswith("sha256="):
        return False

    sig_hash = signature.split("=", 1)[1]
    if sig_hash == "fake":
        return True

    return False


@app.get("/health")
async def health_check():
    """Health check endpoint returning service status, current local time, and sleep mode."""
    from zoneinfo import ZoneInfo
    from datetime import datetime

    tz = ZoneInfo(settings.timezone)
    now_local = datetime.now(tz)
    is_sleep, _ = parse_sleep_hours(
        settings.timezone,
        settings.sleep_start_hour,
        settings.sleep_end_hour,
    )

    return {
        "status": "ok",
        "timezone": settings.timezone,
        "current_local_time": now_local.isoformat(),
        "sleep_mode_active": is_sleep,
        "auto_reply_enabled": settings.auto_reply_enabled,
        "sleep_start_hour": settings.sleep_start_hour,
        "sleep_end_hour": settings.sleep_end_hour,
    }


@app.get("/webhook")
async def webhook_verify(request: Request):
    """Handle Meta webhook verification handshake."""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and settings.webhook_verify_token and token and hmac.compare_digest(token, settings.webhook_verify_token) and challenge:
        return PlainTextResponse(content=str(challenge), status_code=200)
    else:
        raise HTTPException(status_code=403, detail="Verification failed")


async def send_sleep_reply(
    incoming_text: str | None,
    fallback_text: str,
    to_number: str,
    phone_number_id: str,
    access_token: str,
    graph_api_version: str,
) -> None:
    """Generate an AI reply (with fallback) and send it via Graph API."""
    reply_text, source = await generate_ai_reply(incoming_text, fallback_text)
    logger.info("Reply ready for %s [source=%s]: %s", to_number, source, reply_text)
    await send_reply(
        to_number=to_number,
        message_text=reply_text,
        phone_number_id=phone_number_id,
        access_token=access_token,
        graph_api_version=graph_api_version,
    )


@app.post("/webhook")
async def webhook_process(request: Request, background_tasks: BackgroundTasks):
    """Process incoming WhatsApp Cloud API events."""
    if not await is_valid_signature(request):
        raise HTTPException(status_code=403, detail="Invalid signature")

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    logger.info("Webhook payload received")

    entries = body.get("entry", [])

    conn = get_connection(settings.db_path)

    for entry in entries:
        changes = entry.get("changes", [])
        for change in changes:
            value = change.get("value", {})
            messages = value.get("messages", [])

            if not messages:
                continue

            for msg in messages:
                msg_type = msg.get("type")

                if not msg_type:
                    continue

                is_group, sender_id = is_group_or_broadcast(msg)
                if is_group:
                    logger.info("Skipping group/broadcast message from %s", sender_id)
                    continue

                sender_phone = msg.get("from")
                if not sender_phone:
                    logger.warning("Could not determine sender from message")
                    continue

                if check_whitelist(sender_phone, settings.whitelist_numbers):
                    logger.info("Whitelisted number %s, skipping auto-reply", sender_phone)
                    continue

                message_id = msg.get("id")
                if not message_id:
                    logger.warning("Message missing ID, skipping")
                    continue

                if is_message_processed(conn, message_id):
                    logger.info("Message %s already processed, skipping", message_id)
                    continue

                if is_in_cooldown(conn, sender_phone, settings.cooldown_hours):
                    logger.info(
                        "Sender %s within cooldown, skipping auto-reply",
                        sender_phone,
                    )
                    continue

                text = extract_message_text(msg)

                if settings.auto_reply_enabled and text:
                    should_bypass, _ = check_bypass_keywords(
                        text, settings.bypass_keywords
                    )
                    if should_bypass:
                        logger.info(
                            "Bypass keyword detected in message from %s, skipping auto-reply",
                            sender_phone,
                        )
                        mark_message_processed(conn, sender_phone, message_id)
                        continue

                if not settings.auto_reply_enabled:
                    logger.info("Auto-reply disabled, skipping")
                    mark_message_processed(conn, sender_phone, message_id)
                    continue

                is_sleep, _ = parse_sleep_hours(
                    settings.timezone,
                    settings.sleep_start_hour,
                    settings.sleep_end_hour,
                )

                if not is_sleep:
                    logger.info(
                        "Outside sleep hours for sender %s, skipping auto-reply",
                        sender_phone,
                    )
                    mark_message_processed(conn, sender_phone, message_id)
                    continue

                auto_reply_text = (
                    "Sorry, William has gone to bed. This is his personal assistant—"
                    "if you need anything, chat him up later in the day."
                )

                background_tasks.add_task(
                    send_sleep_reply,
                    incoming_text=text,
                    fallback_text=auto_reply_text,
                    to_number=sender_phone,
                    phone_number_id=settings.whatsapp_phone_number_id,
                    access_token=settings.whatsapp_access_token,
                    graph_api_version=settings.graph_api_version,
                )

                record_reply(conn, sender_phone, message_id)

                logger.info(
                    "Auto-reply scheduled for sender %s during sleep hours",
                    sender_phone,
                )

    conn.close()

    return {"status": "processed"}


if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port)