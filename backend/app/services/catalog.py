from __future__ import annotations

from typing import Any

from app.repositories import cars, detailers, drivers, photo_requests, work_orders
from app.services.clock import demo_today, parse_date

STATUS_LABELS = {
    "in_use": {
        "inventory": "Currently earning",
        "status": "Currently being used",
    },
    "idle": {
        "inventory": "Idle — available to earn",
        "status": "Idle",
    },
    "detailing": {
        "inventory": "With detailer",
        "status": "In maintenance (detailing)",
    },
    "pending": {
        "inventory": "Pending review",
        "status": "Pending",
    },
}

SOURCE_LABELS = {
    "admin_web": "Administrator (web)",
    "detailer_ios": "Detailer (iOS)",
    "ai_agent_mcp": "AI agent (chat)",
}


def _name_maps() -> tuple[dict[str, str], dict[str, str]]:
    driver_names = {d["driver_id"]: d["display_name"] for d in drivers.list_all()}
    detailer_names = {
        d["detailer_id"]: f"{d['display_name']} · {d.get('role_label') or d.get('role') or ''}".rstrip(" ·")
        for d in detailers.list_all()
    }
    return driver_names, detailer_names


def enrich_car(car: dict[str, Any], driver_names: dict[str, str] | None = None, detailer_names: dict[str, str] | None = None) -> dict[str, Any]:
    if driver_names is None or detailer_names is None:
        driver_names, detailer_names = _name_maps()
    today = parse_date(demo_today())
    next_clean = parse_date(car["next_clean_due"]) if car.get("next_clean_due") else None
    next_service = parse_date(car["next_service_due"]) if car.get("next_service_due") else None
    clean_overdue = bool(next_clean and next_clean < today)
    service_overdue = bool(next_service and next_service < today)
    service_due_soon = bool(next_service and today <= next_service <= today.fromordinal(today.toordinal() + 7) and not service_overdue)
    labels = STATUS_LABELS.get(car["status"], {"inventory": car["status"], "status": car["status"]})
    out = dict(car)
    out["status_label"] = labels["inventory"]
    out["status_board_label"] = labels["status"]
    out["driver_name"] = driver_names.get(car.get("assigned_driver_id") or "", None)
    out["detailer_name"] = detailer_names.get(car.get("detailer_id") or "", None)
    out["assignee"] = out["driver_name"] or out["detailer_name"]
    out["clean_overdue"] = clean_overdue
    out["service_overdue"] = service_overdue
    out["service_due_soon"] = service_due_soon
    out["needs_attention"] = clean_overdue or service_overdue or service_due_soon
    out["location_live"] = car["status"] == "in_use"
    out["location_note"] = None if car["status"] == "in_use" else "Last known — not live"
    if car["status"] != "in_use":
        out["speed_kmh"] = None
    return out


def list_enriched_cars() -> list[dict[str, Any]]:
    driver_names, detailer_names = _name_maps()
    return [enrich_car(c, driver_names, detailer_names) for c in cars.list_all()]


def get_enriched_car(car_id: str) -> dict[str, Any] | None:
    car = cars.get(car_id)
    if not car:
        car = cars.get_by_plate(car_id)
    if not car:
        needle = car_id.replace(" ", "").lower()
        for item in cars.list_all():
            if item["plate"].replace(" ", "").lower() == needle:
                car = item
                break
    if not car:
        return None
    return enrich_car(car)


def _normalize_task(task: dict[str, Any]) -> dict[str, Any]:
    from app.constants import TASK_STATUS_LABELS

    out = dict(task)
    status = out.get("status")
    if status not in TASK_STATUS_LABELS:
        status = "done" if out.get("completed") or status in {"pending", "signed_off"} else "in_maintenance"
    out["status"] = status
    out["status_label"] = TASK_STATUS_LABELS[status]
    out["completed"] = status == "done"
    return out


def work_order_progress(
    wo: dict[str, Any],
    photos_by_order: dict[str, list[dict[str, Any]]] | None = None,
    cars_by_id: dict[str, dict[str, Any]] | None = None,
    detailers_by_id: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    tasks = [_normalize_task(task) for task in (wo.get("tasks") or [])]
    done = sum(1 for task in tasks if task["status"] == "done")
    pending_tasks = 0
    if photos_by_order is not None:
        photos = photos_by_order.get(wo["work_order_id"], [])
    else:
        photos = photo_requests.list_all({"work_order_id": wo["work_order_id"]})
    pending_photos = [p for p in photos if p["status"] == "pending"]
    uploaded_photos = [p for p in photos if p["status"] == "uploaded"]
    out = dict(wo)
    out["tasks"] = tasks
    out["tasks_completed"] = done
    out["tasks_pending"] = pending_tasks
    out["tasks_total"] = len(tasks)
    out["progress_label"] = "No tasks" if not tasks else f"{done}/{len(tasks)}"
    out["pending_photo_count"] = len(pending_photos)
    out["uploaded_photo_count"] = len(uploaded_photos)
    out["photo_requests"] = photos
    car = (cars_by_id or {}).get(wo["car_id"]) if cars_by_id is not None else cars.get(wo["car_id"])
    car_status = car["status"] if car else None
    out["can_complete"] = wo.get("status") == "open" and car_status == "detailing" and not tasks
    if detailers_by_id is not None:
        detailer = detailers_by_id.get(wo["detailer_id"]) if wo.get("detailer_id") else None
    else:
        detailer = detailers.get(wo["detailer_id"]) if wo.get("detailer_id") else None
    out["plate"] = car["plate"] if car else None
    out["make"] = car["make"] if car else None
    out["model"] = car["model"] if car else None
    out["year"] = car["year"] if car else None
    out["colour"] = car["colour"] if car else None
    out["car_status"] = car["status"] if car else None
    out["detailer_name"] = detailer["display_name"] if detailer else None
    out["detailer_role"] = (detailer.get("role_label") or detailer.get("role")) if detailer else None
    out["detailer_shift"] = detailer["shift"] if detailer else None
    return out


def list_enriched_work_orders(query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    orders = work_orders.list_all(query)
    photos_by_order: dict[str, list[dict[str, Any]]] = {}
    for photo in photo_requests.list_all():
        photos_by_order.setdefault(photo["work_order_id"], []).append(photo)
    cars_by_id = {car["car_id"]: car for car in cars.list_all()}
    detailers_by_id = {item["detailer_id"]: item for item in detailers.list_all()}
    return [work_order_progress(wo, photos_by_order, cars_by_id, detailers_by_id) for wo in orders]
