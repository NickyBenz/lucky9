from __future__ import annotations

from flask import Flask, g, request

ALLOWED_SOURCES = {"admin_web", "detailer_ios", "ai_agent_mcp"}


def register_auth(app: Flask) -> None:
    @app.before_request
    def attach_actor():
        source = (request.headers.get("X-Actor-Source") or "admin_web").strip()
        if source not in ALLOWED_SOURCES:
            source = "admin_web"
        g.actor_source = source
        g.persona = request.headers.get("X-Demo-Persona") or (
            "detailer" if source == "detailer_ios" else "admin"
        )


def actor_source() -> str:
    return getattr(g, "actor_source", "admin_web")
