from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, find_one, insert_one, update_one


COL = "drivers"


def ensure_indexes() -> None:
    collection(COL).create_index("driver_id", unique=True)


def get(driver_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"driver_id": driver_id})


def list_all() -> list[dict[str, Any]]:
    return find_many(COL, sort=[("driver_id", 1)])


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def patch(driver_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
    return update_one(COL, {"driver_id": driver_id}, {"$set": fields})
