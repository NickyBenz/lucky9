from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, find_one, insert_one, replace_one, update_one


COL = "cars"


def ensure_indexes() -> None:
    col = collection(COL)
    col.create_index("car_id", unique=True)
    col.create_index("plate", unique=True)
    col.create_index("status")
    col.create_index("make")


def get(car_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"car_id": car_id})


def get_by_plate(plate: str) -> dict[str, Any] | None:
    return find_one(COL, {"plate": plate})


def list_all() -> list[dict[str, Any]]:
    return find_many(COL, sort=[("car_id", 1)])


def save(doc: dict[str, Any]) -> dict[str, Any]:
    return replace_one(COL, {"car_id": doc["car_id"]}, doc)


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def patch(car_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
    return update_one(COL, {"car_id": car_id}, {"$set": fields})
