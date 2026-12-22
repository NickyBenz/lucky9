from flask import Blueprint, jsonify

from app.services.event_bus import event_bus

bp = Blueprint("demo", __name__)


@bp.post("/demo/reset")
def reset():
    from scripts.seed import reset_demo

    reset_demo()
    event_bus.publish("demo.reset", {"ok": True})
    return jsonify({"ok": True, "message": "Demo data restored to the 12-car baseline"})
