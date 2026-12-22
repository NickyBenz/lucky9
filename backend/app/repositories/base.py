from __future__ import annotations

from typing import Any

from pymongo.collection import Collection

from app.extensions import get_db, serialize_doc, serialize_docs


def collection(name: str) -> Collection:
    return get_db()[name]


def find_one(name: str, query: dict[str, Any]) -> dict[str, Any] | None:
    return serialize_doc(collection(name).find_one(query))


def find_many(name: str, query: dict[str, Any] | None = None, sort: list | None = None) -> list[dict[str, Any]]:
    cursor = collection(name).find(query or {})
    if sort:
        cursor = cursor.sort(sort)
    return serialize_docs(list(cursor))


def insert_one(name: str, doc: dict[str, Any]) -> dict[str, Any]:
    collection(name).insert_one(dict(doc))
    return serialize_doc(doc)  # type: ignore[return-value]


def replace_one(name: str, query: dict[str, Any], doc: dict[str, Any]) -> dict[str, Any]:
    collection(name).replace_one(query, dict(doc), upsert=True)
    return serialize_doc(doc)  # type: ignore[return-value]


def update_one(name: str, query: dict[str, Any], update: dict[str, Any]) -> dict[str, Any] | None:
    collection(name).update_one(query, update)
    return find_one(name, query)


def delete_many(name: str, query: dict[str, Any] | None = None) -> int:
    result = collection(name).delete_many(query or {})
    return result.deleted_count


def count(name: str, query: dict[str, Any] | None = None) -> int:
    return collection(name).count_documents(query or {})
