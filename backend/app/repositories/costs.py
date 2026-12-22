from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, insert_one


COL = "costs"


def ensure_indexes() -> None:
    col = collection(COL)
    col.create_index("car_id")
    col.create_index("category")
    col.create_index("date")
    col.create_index("cost_id", unique=True)


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def list_all(query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return find_many(COL, query or {}, sort=[("date", 1)])


def next_id() -> str:
    existing = list_all()
    return f"COST-{len(existing) + 1:03d}"
