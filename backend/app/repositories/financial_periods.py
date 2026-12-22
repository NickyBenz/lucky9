from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, find_one, insert_one, replace_one


COL = "financial_periods"


def ensure_indexes() -> None:
    collection(COL).create_index([("car_id", 1), ("period", 1)], unique=True)


def get(car_id: str, period: str) -> dict[str, Any] | None:
    return find_one(COL, {"car_id": car_id, "period": period})


def list_period(period: str) -> list[dict[str, Any]]:
    return find_many(COL, {"period": period}, sort=[("car_id", 1)])


def list_all() -> list[dict[str, Any]]:
    return find_many(COL, sort=[("period", 1), ("car_id", 1)])


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def save(doc: dict[str, Any]) -> dict[str, Any]:
    return replace_one(COL, {"car_id": doc["car_id"], "period": doc["period"]}, doc)
