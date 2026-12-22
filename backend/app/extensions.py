from __future__ import annotations

from typing import Any

from flask import Flask, current_app
from pymongo import MongoClient
from pymongo.database import Database

_client: MongoClient | None = None
_db: Database | None = None


def init_mongo(app: Flask) -> None:
    global _client, _db
    _client = MongoClient(app.config["MONGO_URI"], serverSelectionTimeoutMS=5000)
    db_name = app.config["MONGO_URI"].rsplit("/", 1)[-1].split("?")[0] or "lucky9"
    _db = _client[db_name]
    app.extensions["mongo_client"] = _client
    app.extensions["mongo_db"] = _db


def get_client() -> MongoClient:
    if _client is None:
        raise RuntimeError("Mongo client is not initialised")
    return _client


def get_db() -> Database:
    if _db is None:
        db = current_app.extensions.get("mongo_db")
        if db is None:
            raise RuntimeError("Mongo database is not initialised")
        return db
    return _db


def close_mongo() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
    _client = None
    _db = None


def mongo_ok() -> bool:
    try:
        get_db().command("ping")
        return True
    except Exception:  # noqa: BLE001
        return False


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    out = dict(doc)
    out.pop("_id", None)
    return out


def serialize_docs(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [serialize_doc(d) for d in docs if d is not None]  # type: ignore[misc]
