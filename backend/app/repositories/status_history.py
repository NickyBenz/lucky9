from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, insert_one


COL = "status_history"


def ensure_indexes() -> None:
    collection(COL).create_index([("car_id", 1), ("at", 1)])


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def list_for_car(car_id: str) -> list[dict[str, Any]]:
    return find_many(COL, {"car_id": car_id}, sort=[("at", 1)])


def list_all() -> list[dict[str, Any]]:
    return find_many(COL, sort=[("at", 1)])
