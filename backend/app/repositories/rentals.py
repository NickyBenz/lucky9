from __future__ import annotations

from typing import Any

from app.repositories.base import collection, find_many, find_one, insert_one, replace_one


COL = "rentals"


def ensure_indexes() -> None:
    col = collection(COL)
    col.create_index("rental_id", unique=True)
    col.create_index("plate")
    col.create_index("starts_at")
    col.create_index("ends_at")


def get(rental_id: str) -> dict[str, Any] | None:
    return find_one(COL, {"rental_id": rental_id})


def list_all(query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return find_many(COL, query or {}, sort=[("rental_id", 1)])


def insert(doc: dict[str, Any]) -> dict[str, Any]:
    return insert_one(COL, doc)


def save(doc: dict[str, Any]) -> dict[str, Any]:
    return replace_one(COL, {"rental_id": doc["rental_id"]}, doc)


def next_id() -> str:
    nums = []
    for doc in list_all():
        try:
            nums.append(int(str(doc["rental_id"]).split("-")[1]))
        except (IndexError, ValueError, KeyError):
            continue
    nxt = (max(nums) if nums else 0) + 1
    return f"RENT-{nxt:03d}"


def next_entry_id(doc: dict[str, Any]) -> str:
    nums = []
    for entry in doc.get("entries") or []:
        try:
            nums.append(int(str(entry["entry_id"]).split("-")[1]))
        except (IndexError, ValueError, KeyError):
            continue
    nxt = (max(nums) if nums else 0) + 1
    return f"RE-{nxt:03d}"
