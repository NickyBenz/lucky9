from __future__ import annotations

from typing import Any

from app.constants import DEFAULT_TASKS_BY_ROLE, ROLE_LABELS
from app.errors import APIError, ConflictError, NotFoundError
from app.repositories import detailers, work_orders
from app.services.event_bus import event_bus


def enrich_detailer(detailer: dict[str, Any]) -> dict[str, Any]:
    out = dict(detailer)
    role = out.get("role") or ""
    out["role_label"] = out.get("role_label") or ROLE_LABELS.get(role, role.title() if role else None)
    return out


def list_detailers() -> list[dict[str, Any]]:
    return [enrich_detailer(item) for item in detailers.list_all()]


def _role_fields(role: str) -> tuple[str, str]:
    label = " ".join((role or "").split())
    if not label:
        raise APIError("Role is required")
    key = label.lower()
    if key in ROLE_LABELS:
        return key, ROLE_LABELS[key]
    return key.replace(" ", "_"), label


def create_detailer(display_name: str, role: str, default_tasks: list[str] | None = None) -> dict[str, Any]:
    name = display_name.strip()
    if not name:
        raise APIError("Name is required")
    slug, role_label = _role_fields(role)
    tasks = [title.strip() for title in (default_tasks or []) if title and title.strip()]
    doc = {
        "detailer_id": detailers.next_id(),
        "display_name": name,
        "shift": "Day",
        "role": slug,
        "role_label": role_label,
        "default_tasks": tasks or list(DEFAULT_TASKS_BY_ROLE.get(slug, [])),
    }
    detailers.insert(doc)
    event_bus.publish("detailer.updated", {"detailer": doc})
    return doc


def remove_detailer(detailer_id: str) -> dict[str, Any]:
    detailer = detailers.get(detailer_id)
    if not detailer:
        raise NotFoundError(f"Detailer {detailer_id} was not found")
    open_orders = work_orders.list_all({"detailer_id": detailer_id, "status": "open"})
    if open_orders:
        cars = ", ".join(order["car_id"] for order in open_orders)
        raise ConflictError(f"{detailer['display_name']} still has cars in servicing: {cars}")
    detailers.delete(detailer_id)
    event_bus.publish("detailer.updated", {"detailer_id": detailer_id, "removed": True})
    return {"ok": True, "detailer_id": detailer_id}
