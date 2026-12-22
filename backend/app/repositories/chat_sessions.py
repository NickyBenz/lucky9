from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_one, replace_one


COL = "chat_sessions"


def ensure_indexes() -> None:
    collection(COL).create_index("session_id", unique=True)


def get(session_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"session_id": session_id})


def save(doc: dict[str, Any]) -> dict[str, Any]:
    return replace_one(COL, {"session_id": doc["session_id"]}, doc)
