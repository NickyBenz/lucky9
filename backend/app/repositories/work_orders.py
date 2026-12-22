from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, find_one, insert_one, replace_one


COL = "work_orders"


def ensure_indexes() -> None:
    col = collection(COL)
    col.create_index("work_order_id", unique=True)
    col.create_index("car_id")
    col.create_index("detailer_id")
    col.create_index("status")


def get(work_order_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"work_order_id": work_order_id})


def list_all(query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return find_many(COL, query or {}, sort=[("work_order_id", 1)])


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def save(doc: dict[str, Any]) -> dict[str, Any]:
    return replace_one(COL, {"work_order_id": doc["work_order_id"]}, doc)


def next_id() -> str:
    existing = [d["work_order_id"] for d in list_all()]
    nums = []
    for wid in existing:
        try:
            nums.append(int(wid.split("-")[1]))
        except (IndexError, ValueError):
            continue
    nxt = (max(nums) if nums else 12) + 1
    return f"WO-{nxt:03d}"
