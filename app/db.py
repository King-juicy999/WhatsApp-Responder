import sqlite3
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple


def get_connection(db_path: str) -> sqlite3.Connection:
    """Get a connection to the SQLite database, creating tables if needed."""
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cooldowns (
            sender TEXT PRIMARY KEY,
            last_replied_at TEXT NOT NULL
        )
    """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS processed_messages (
            message_id TEXT PRIMARY KEY,
            sender TEXT NOT NULL,
            received_at TEXT NOT NULL
        )
    """
    )
    conn.commit()
    return conn


def is_in_cooldown(conn: sqlite3.Connection, sender: str, cooldown_hours: int) -> bool:
    """Check if a sender is within the rolling cooldown window."""
    row = conn.execute(
        "SELECT last_replied_at FROM cooldowns WHERE sender = ?",
        (sender,),
    ).fetchone()

    if row is None:
        return False

    last_replied = datetime.fromisoformat(row[0])
    now = datetime.now(last_replied.tzinfo) if last_replied.tzinfo else datetime.now()
    elapsed = now - last_replied

    return elapsed < timedelta(hours=cooldown_hours)


def record_reply(conn: sqlite3.Connection, sender: str, message_id: str) -> None:
    """Record that a reply was sent to a sender, and mark the message as processed."""
    now_utc = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT OR REPLACE INTO cooldowns (sender, last_replied_at)
        VALUES (?, ?)
    """,
        (sender, now_utc),
    )
    conn.execute(
        """
        INSERT OR REPLACE INTO processed_messages (message_id, sender, received_at)
        VALUES (?, ?, ?)
    """,
        (message_id, sender, now_utc),
    )
    conn.commit()


def mark_message_processed(conn: sqlite3.Connection, sender: str, message_id: str) -> None:
    """Mark a message ID as processed without triggering sender cooldown."""
    now_utc = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT OR REPLACE INTO processed_messages (message_id, sender, received_at)
        VALUES (?, ?, ?)
    """,
        (message_id, sender, now_utc),
    )
    conn.commit()


def is_message_processed(conn: sqlite3.Connection, message_id: str) -> bool:
    """Check if a message ID has already been processed."""
    row = conn.execute(
        "SELECT 1 FROM processed_messages WHERE message_id = ?",
        (message_id,),
    ).fetchone()
    return row is not None


def add_whitelist_number(conn: sqlite3.Connection, number: str) -> None:
    """Add a number to the whitelist (kept simple; env-driven is preferred)."""
    pass  # Whitelist is configured via env, not stored in DB


def get_whitelist_numbers() -> list[str]:
    """Return the whitelist numbers from configuration."""
    # This is read from env in config.py; kept for interface consistency
    from .config import settings
    return settings.whitelist_numbers
