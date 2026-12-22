from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, find_one, insert_one


COL = "detailers"


def ensure_indexes() -> None:
    collection(COL).create_index("detailer_id", unique=True)


def get(detailer_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"detailer_id": detailer_id})


def list_all() -> list[dict[str, Any]]:
    return find_many(COL, sort=[("detailer_id", 1)])


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)
