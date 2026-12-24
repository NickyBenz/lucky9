from __future__ import annotations

from typing import Any

from app.repositories.base import collection, delete_many, find_many, find_one, insert_one, replace_one


COL = "photo_requests"


def ensure_indexes() -> None:
    col = collection(COL)
    col.create_index("request_id", unique=True)
    col.create_index("work_order_id")
    col.create_index("status")
    col.create_index("car_id")


def get(request_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"request_id": request_id})


def list_all(query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return find_many(COL, query or {}, sort=[("request_id", 1)])


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def save(doc: dict[str, Any]) -> dict[str, Any]:
    return replace_one(COL, {"request_id": doc["request_id"]}, doc)


def delete_for_task(work_order_id: str, task_id: str) -> int:
    return delete_many(COL, {"work_order_id": work_order_id, "task_id": task_id})


def next_id() -> str:
    existing = [d["request_id"] for d in list_all()]
    nums = []
    for rid in existing:
        try:
            nums.append(int(rid.split("-")[1]))
        except (IndexError, ValueError):
            continue
    nxt = (max(nums) if nums else 12) + 1
    return f"PR-{nxt:03d}"
