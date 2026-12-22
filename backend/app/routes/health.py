from flask import Blueprint, current_app, jsonify

from app.extensions import mongo_ok

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    mongo = mongo_ok()
    key_configured = bool(current_app.config.get("DEEPSEEK_API_KEY"))
    status = "ok" if mongo else "degraded"
    code = 200 if mongo else 503
    return (
        jsonify(
            {
                "status": status,
                "mongo": mongo,
                "ai_configured": key_configured,
                "service": "lucky9-backend",
            }
        ),
        code,
    )
