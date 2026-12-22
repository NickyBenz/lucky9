from __future__ import annotations

import os
import time

from flask import Flask, send_from_directory
from flask_cors import CORS

from app.auth.middleware import register_auth
from app.config import Config
from app.errors import register_error_handlers
from app.extensions import close_mongo, get_db, init_mongo
from app.routes import register_blueprints
from app.storage.local import LocalPhotoStorage


def create_app(config_object: type[Config] | None = None) -> Flask:
    app = Flask(__name__)
    cfg = config_object or Config
    app.config.from_object(cfg)

    origins = [o.strip() for o in app.config["CORS_ORIGINS"].split(",") if o.strip()]
    CORS(app, resources={r"/api/*": {"origins": origins or "*"}, r"/uploads/*": {"origins": origins or "*"}})

    init_mongo(app)
    register_error_handlers(app)
    register_auth(app)
    register_blueprints(app)

    storage = LocalPhotoStorage(app.config["PHOTO_UPLOAD_DIR"])
    app.extensions["photo_storage"] = storage

    @app.get("/uploads/<path:filename>")
    def uploaded_file(filename: str):
        return send_from_directory(app.config["PHOTO_UPLOAD_DIR"], filename)

    @app.get("/")
    def root():
        return {"service": "lucky9-backend", "docs": "/api/v1/health"}

    if not app.config.get("TESTING"):
        _bootstrap(app)

    return app


def _bootstrap(app: Flask) -> None:
    from scripts.seed import seed_if_empty
    from app.adapters.telemetry import start_telemetry_loop

    last_error = None
    for _ in range(30):
        try:
            get_db().command("ping")
            last_error = None
            break
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(1)
    if last_error:
        app.logger.error("MongoDB not reachable at startup: %s", last_error)
        return

    seed_if_empty()
    start_telemetry_loop(app)


def shutdown_app() -> None:
    close_mongo()
