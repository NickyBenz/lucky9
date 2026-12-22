from flask import Blueprint, jsonify

from app.adapters.telemetry import telemetry_snapshot

bp = Blueprint("telemetry", __name__)


@bp.get("/telemetry")
def telemetry():
    return jsonify({"cars": telemetry_snapshot(), "simulated": True})
