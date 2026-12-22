from flask import Blueprint, Response

from app.services.event_bus import event_bus

bp = Blueprint("events", __name__)


@bp.get("/events")
def events():
    q = event_bus.subscribe()
    return Response(
        event_bus.stream(q),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
