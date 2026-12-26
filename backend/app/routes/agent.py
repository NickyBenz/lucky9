from __future__ import annotations

import json

from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context

from app.agent.orchestrator import AgentNotConfigured, AgentUnavailable, run_chat, run_oneshot
from app.repositories import chat_sessions
from app.schemas.requests import AgentContextRequest, ChatRequest

bp = Blueprint("agent", __name__)


def _error_payload(exc: Exception) -> tuple[dict, int]:
    if isinstance(exc, AgentNotConfigured):
        return (
            {
                "error": {
                    "code": "agent_not_configured",
                    "message": str(exc),
                    "details": {},
                }
            },
            503,
        )
    return (
        {
            "error": {
                "code": "agent_unavailable",
                "message": str(exc)
                if str(exc).startswith("AI agent")
                else f"AI agent unavailable: the AI service returned an error ({exc}). Please try again.",
                "details": {},
            }
        },
        502,
    )


@bp.get("/agent/status")
def status():
    configured = bool(current_app.config.get("DEEPSEEK_API_KEY"))
    return jsonify(
        {
            "configured": configured,
            "model": current_app.config.get("DEEPSEEK_MODEL"),
            "live": True,
        }
    )


@bp.post("/agent/chat")
def chat():
    body = ChatRequest.model_validate(request.get_json(force=True) or {})

    def generate():
        try:
            for event in run_chat(
                body.message,
                session_id=body.session_id,
                filters=body.filters,
                selected_car_id=body.selected_car_id,
                period=body.period,
                page=body.page,
            ):
                yield f"event: {event['type']}\ndata: {json.dumps(event, default=str)}\n\n"
        except (AgentNotConfigured, AgentUnavailable) as exc:
            payload, _ = _error_payload(exc)
            yield f"event: error\ndata: {json.dumps(payload)}\n\n"
        except Exception as exc:  # noqa: BLE001
            payload, _ = _error_payload(AgentUnavailable(str(exc)))
            yield f"event: error\ndata: {json.dumps(payload)}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@bp.post("/agent/inventory-summary")
def inventory_summary():
    body = AgentContextRequest.model_validate(request.get_json(force=True) or {})
    prompt = (
        "Summarize the fleet inventory statistics from live data. "
        "Include total cars, currently earning, idle and available to earn, with detailers, "
        "overdue weekly cleaning, 180-day servicing overdue or due within 7 days, and a brief margin highlight. "
        "Respect the active dashboard filters."
    )
    try:
        text = run_oneshot(
            prompt,
            filters=body.filters,
            selected_car_id=body.selected_car_id,
            period=body.period or "2026-11",
            page="inventory",
        )
        return jsonify({"summary": text, "live": True})
    except (AgentNotConfigured, AgentUnavailable) as exc:
        payload, code = _error_payload(exc)
        return jsonify(payload), code


@bp.post("/agent/car-description")
def car_description():
    body = AgentContextRequest.model_validate(request.get_json(force=True) or {})
    car_id = body.car_id or body.selected_car_id
    if not car_id:
        return jsonify({"error": {"code": "validation_error", "message": "car_id is required", "details": {}}}), 400
    prompt = (
        f"Describe this car from live data: {car_id}. "
        "Include make, model, year, colour, odometer, status, driver or detailer, work-order progress, "
        "photo evidence status, location and speed if in use, cleaning and servicing dates, and margin for the selected period."
    )
    try:
        text = run_oneshot(
            prompt,
            filters=body.filters,
            selected_car_id=car_id,
            period=body.period or "2026-11",
            page="inventory",
        )
        return jsonify({"description": text, "car_id": car_id, "live": True})
    except (AgentNotConfigured, AgentUnavailable) as exc:
        payload, code = _error_payload(exc)
        return jsonify(payload), code


@bp.post("/agent/margin-narrative")
def margin_narrative():
    body = AgentContextRequest.model_validate(request.get_json(force=True) or {})
    period = body.period or "2026-11"
    prompt = (
        f"Write a profitability analysis for period {period} from live financial data. "
        "Cover fleet margin, loss-making cars and their largest cost drivers, revenue of cars in use versus their costs, "
        "idle-car maintenance costs, servicing expenditure, and rented-car margin. Mention the illustrative 30% company share of driver revenue after Uber's cut. "
        "Give concise recommendations."
    )
    try:
        text = run_oneshot(
            prompt,
            filters=body.filters,
            selected_car_id=body.selected_car_id,
            period=period,
            page="margin",
        )
        return jsonify({"narrative": text, "period": period, "live": True})
    except (AgentNotConfigured, AgentUnavailable) as exc:
        payload, code = _error_payload(exc)
        return jsonify(payload), code


def _public_session(session: dict | None):
    if not session:
        return jsonify({"session_id": None, "messages": []})
    return jsonify(
        {
            "session_id": session.get("session_id"),
            "messages": session.get("messages") or [],
            "updated_at": session.get("updated_at"),
        }
    )


@bp.get("/agent/sessions")
def list_sessions():
    return jsonify({"sessions": chat_sessions.list_chats()})


@bp.get("/agent/sessions/latest")
def latest_session():
    return _public_session(chat_sessions.latest_chat())


@bp.get("/agent/sessions/<session_id>")
def get_session(session_id: str):
    return _public_session(chat_sessions.get(session_id))


@bp.post("/agent/reset-chat")
def reset_chat():
    payload = request.get_json(silent=True) or {}
    session_id = payload.get("session_id")
    if session_id:
        existing = chat_sessions.get(session_id) or {}
        chat_sessions.save(
            {
                "session_id": session_id,
                "kind": existing.get("kind") or "chat",
                "messages": [],
                "created_at": existing.get("created_at") or "",
                "updated_at": "",
            }
        )
    return jsonify({"ok": True})
