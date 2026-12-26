from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, find_one, replace_one


COL = "chat_sessions"


def ensure_indexes() -> None:
    collection(COL).create_index("session_id", unique=True)


def get(session_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"session_id": session_id})


def save(doc: dict[str, Any]) -> dict[str, Any]:
    return replace_one(COL, {"session_id": doc["session_id"]}, doc)


ONESHOT_PREFIXES = (
    "Summarize the fleet inventory statistics",
    "Describe this car from live data:",
    "Write a profitability analysis",
)


def _is_chat(session: dict[str, Any]) -> bool:
    if session.get("kind") == "oneshot":
        return False
    messages = session.get("messages") or []
    if not messages:
        return False
    first_user = next((item.get("content") or "" for item in messages if item.get("role") == "user"), "")
    if session.get("kind") != "chat" and first_user.startswith(ONESHOT_PREFIXES):
        return False
    return True


def latest_chat() -> dict[str, Any] | None:
    for session in find_many(COL, {}, sort=[("updated_at", -1)]):
        if _is_chat(session):
            return session
    return None


def list_chats() -> list[dict[str, Any]]:
    chats: list[dict[str, Any]] = []
    for session in find_many(COL, {}, sort=[("updated_at", -1)]):
        if not _is_chat(session):
            continue
        messages = session.get("messages") or []
        first_user = next((item.get("content") or "" for item in messages if item.get("role") == "user"), "Chat")
        title = " ".join(first_user.split())
        chats.append(
            {
                "session_id": session.get("session_id"),
                "title": title[:80] or "Chat",
                "updated_at": session.get("updated_at"),
                "message_count": len(messages),
            }
        )
    return chats
