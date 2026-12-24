from __future__ import annotations

from typing import Any

from app.auth.middleware import actor_source
from app.errors import APIError, ConflictError, NotFoundError
from app.repositories import cars, detailers, drivers, status_history, work_orders
from app.services.catalog import enrich_car, get_enriched_car, work_order_progress
from app.services.clock import demo_today, now_iso
from app.services.event_bus import event_bus
from app.services.rental_service import refuse_if_rented
from app.constants import DEFAULT_TASKS_BY_ROLE

VALID_STATUSES = {"in_use", "idle", "detailing", "pending"}
WORKSHOP_STATUSES = {"detailing", "pending"}


def _require_car(car_id: str) -> dict[str, Any]:
    refuse_if_rented(car_id)
    car = cars.get(car_id)
    if not car:
        enriched = get_enriched_car(car_id)
        if enriched:
            car = cars.get(enriched["car_id"])
    if not car:
        raise NotFoundError(f"Car {car_id} was not found")
    return car


def _append_history(car_id: str, from_status: str | None, to_status: str, trigger: str, source: str | None = None) -> None:
    status_history.insert(
        {
            "car_id": car_id,
            "from_status": from_status,
            "to_status": to_status,
            "trigger": trigger,
            "source": source or actor_source(),
            "at": now_iso(),
        }
    )


def _publish_car(car_id: str) -> dict[str, Any]:
    car = enrich_car(cars.get(car_id))  # type: ignore[arg-type]
    event_bus.publish("car.updated", {"car": car})
    return car


def _unassign_driver(car: dict[str, Any]) -> None:
    driver_id = car.get("assigned_driver_id")
    if driver_id:
        drivers.patch(driver_id, {"assigned_car_id": None})


def _assign_driver(car_id: str, driver_id: str) -> None:
    driver = drivers.get(driver_id)
    if not driver:
        raise NotFoundError(f"Driver {driver_id} was not found")
    if not driver.get("active"):
        raise APIError(f"Driver {driver_id} is inactive")
    if driver.get("assigned_car_id") and driver["assigned_car_id"] != car_id:
        raise ConflictError(f"Driver {driver_id} is already assigned to {driver['assigned_car_id']}")
    drivers.patch(driver_id, {"assigned_car_id": car_id})


def _task_doc(task_id: str, title: str) -> dict[str, Any]:
    return {
        "task_id": task_id,
        "title": title,
        "status": "in_maintenance",
        "completed": False,
        "completed_at": None,
    }


def _default_tasks(detailer: dict[str, Any]) -> list[dict[str, Any]]:
    titles = detailer.get("default_tasks") or DEFAULT_TASKS_BY_ROLE.get(detailer.get("role") or "", []) or ["Complete servicing"]
    return [_task_doc(f"T{i}", title) for i, title in enumerate(titles, start=1)]


def create_work_order(car_id: str, detailer_id: str, reason: str = "Servicing", tasks: list[str] | None = None) -> dict[str, Any]:
    detailer = detailers.get(detailer_id)
    if not detailer:
        raise NotFoundError(f"Detailer {detailer_id} was not found")
    wo_id = work_orders.next_id()
    cleaned = [title.strip() for title in (tasks or []) if title and title.strip()]
    task_docs = [_task_doc(f"T{i}", title) for i, title in enumerate(cleaned, start=1)] if cleaned else _default_tasks(detailer)
    if not task_docs:
        raise APIError("Add at least one task")
    doc = {
        "work_order_id": wo_id,
        "car_id": car_id,
        "detailer_id": detailer_id,
        "reason": reason,
        "status": "open",
        "tasks": task_docs,
        "opened_at": now_iso(),
        "completed_at": None,
        "reject_note": None,
        "sign_off_note": None,
    }
    work_orders.insert(doc)
    event_bus.publish("work_order.updated", {"work_order": work_order_progress(doc)})
    return doc


def send_to_detailer(car_id: str, detailer_id: str, reason: str = "Servicing", tasks: list[str] | None = None) -> dict[str, Any]:
    car = _require_car(car_id)
    if car["status"] in WORKSHOP_STATUSES and car.get("active_work_order_id"):
        raise ConflictError(f"{car_id} is already with a detailer")
    from_status = car["status"]
    _unassign_driver(car)
    wo = create_work_order(car["car_id"], detailer_id, reason, tasks)
    cars.patch(
        car["car_id"],
        {
            "status": "detailing",
            "assigned_driver_id": None,
            "detailer_id": detailer_id,
            "active_work_order_id": wo["work_order_id"],
            "location": f"Detail bay — {detailer_id}",
            "speed_kmh": None,
            "telemetry_updated_at": None,
        },
    )
    if from_status != "detailing":
        _append_history(car["car_id"], from_status, "detailing", f"Sent to detailer ({reason})")
    updated = _publish_car(car["car_id"])
    return {
        "ok": True,
        "car": updated,
        "work_order": work_order_progress(wo),
        "from_status": from_status,
        "to_status": "detailing",
    }


def assign_driver(car_id: str, driver_id: str) -> dict[str, Any]:
    car = _require_car(car_id)
    if car["status"] in WORKSHOP_STATUSES:
        raise APIError(f"{car['car_id']} is in servicing and must return to idle before going into use")
    from_status = car["status"]
    if car.get("assigned_driver_id") and car["assigned_driver_id"] != driver_id:
        _unassign_driver(car)
    _assign_driver(car["car_id"], driver_id)
    cars.patch(
        car["car_id"],
        {
            "status": "in_use",
            "assigned_driver_id": driver_id,
            "detailer_id": None,
            "active_work_order_id": None,
            "speed_kmh": car.get("speed_kmh") or 18,
            "telemetry_updated_at": now_iso(),
        },
    )
    if from_status != "in_use":
        _append_history(car["car_id"], from_status, "in_use", f"Assigned driver {driver_id}")
    updated = _publish_car(car["car_id"])
    return {"ok": True, "car": updated, "from_status": from_status, "to_status": "in_use"}


def return_car(car_id: str) -> dict[str, Any]:
    car = _require_car(car_id)
    if car["status"] != "in_use":
        raise APIError(f"{car['car_id']} is not currently being used")
    from_status = car["status"]
    _unassign_driver(car)
    cars.patch(
        car["car_id"],
        {
            "status": "idle",
            "assigned_driver_id": None,
            "location": "Depot — Kowloon Bay",
            "lat": 22.3236,
            "lng": 114.2135,
            "speed_kmh": None,
            "telemetry_updated_at": None,
        },
    )
    _append_history(car["car_id"], from_status, "idle", "Returned to depot")
    updated = _publish_car(car["car_id"])
    return {"ok": True, "car": updated, "from_status": from_status, "to_status": "idle"}


def update_status(
    car_id: str,
    status: str,
    driver_id: str | None = None,
    detailer_id: str | None = None,
    override: bool = False,
    reason: str | None = None,
) -> dict[str, Any]:
    if status not in VALID_STATUSES:
        raise APIError(f"Invalid status {status}")
    car = _require_car(car_id)
    current = car["status"]
    if current == status and status != "detailing":
        return {"ok": True, "car": enrich_car(car), "from_status": current, "to_status": status, "unchanged": True}

    if current in WORKSHOP_STATUSES and status == "in_use" and not override:
        raise APIError(
            f"{car['car_id']} is in servicing and goes to idle when work is signed off, not directly to in use. Pass override to force this change."
        )

    if status == "detailing":
        chosen = detailer_id or car.get("detailer_id") or "DET-01"
        return send_to_detailer(car["car_id"], chosen, reason or "Servicing")

    if status == "in_use":
        chosen_driver = driver_id or car.get("assigned_driver_id")
        if not chosen_driver:
            available = next((d for d in drivers.list_all() if d.get("active") and not d.get("assigned_car_id")), None)
            if not available:
                raise APIError("Moving a car to in_use requires a driver")
            chosen_driver = available["driver_id"]
        if current in WORKSHOP_STATUSES and override:
            _close_open_work_order(car, trigger="Admin override to in use")
        return assign_driver(car["car_id"], chosen_driver)

    # idle
    if current == "in_use":
        return return_car(car["car_id"])
    if current in WORKSHOP_STATUSES:
        _close_open_work_order(car, trigger=reason or "Returned to idle")
        cars.patch(
            car["car_id"],
            {
                "status": "idle",
                "detailer_id": None,
                "active_work_order_id": None,
                "assigned_driver_id": None,
                "location": "Depot — Kowloon Bay",
                "lat": 22.3236,
                "lng": 114.2135,
                "speed_kmh": None,
            },
        )
        _append_history(car["car_id"], current, "idle", reason or "Returned to idle")
        updated = _publish_car(car["car_id"])
        return {"ok": True, "car": updated, "from_status": current, "to_status": "idle"}

    return {"ok": True, "car": enrich_car(car), "from_status": current, "to_status": status, "unchanged": True}


def _close_open_work_order(car: dict[str, Any], trigger: str) -> None:
    wo_id = car.get("active_work_order_id")
    if not wo_id:
        return
    wo = work_orders.get(wo_id)
    if not wo or wo.get("status") != "open":
        return
    wo["status"] = "complete"
    wo["completed_at"] = now_iso()
    work_orders.save(wo)
    event_bus.publish("work_order.updated", {"work_order": work_order_progress(wo)})


def mark_pending_review(car_id: str, trigger: str = "All servicing tasks completed") -> dict[str, Any]:
    car = _require_car(car_id)
    from_status = car["status"]
    cars.patch(car_id, {"status": "pending"})
    if from_status != "pending":
        _append_history(car_id, from_status, "pending", trigger)
    return _publish_car(car_id)


def mark_detailing_after_reject(car_id: str, trigger: str) -> dict[str, Any]:
    car = _require_car(car_id)
    from_status = car["status"]
    cars.patch(car_id, {"status": "detailing"})
    if from_status != "detailing":
        _append_history(car_id, from_status, "detailing", trigger)
    return _publish_car(car_id)


def mark_idle_after_detailing(car_id: str, trigger: str = "All detailer tasks complete") -> dict[str, Any]:
    car = _require_car(car_id)
    from_status = car["status"]
    cars.patch(
        car_id,
        {
            "status": "idle",
            "detailer_id": None,
            "active_work_order_id": None,
            "assigned_driver_id": None,
            "location": "Depot — Kowloon Bay",
            "lat": 22.3236,
            "lng": 114.2135,
            "speed_kmh": None,
            "telemetry_updated_at": None,
        },
    )
    if from_status != "idle":
        _append_history(car_id, from_status, "idle", trigger)
    return _publish_car(car_id)


def car_detail(car_id: str) -> dict[str, Any]:
    car = get_enriched_car(car_id)
    if not car:
        raise NotFoundError(f"Car {car_id} was not found")
    history = status_history.list_for_car(car["car_id"])
    wo = None
    if car.get("active_work_order_id"):
        raw = work_orders.get(car["active_work_order_id"])
        if raw:
            wo = work_order_progress(raw)
    return {"car": car, "status_history": history, "work_order": wo, "demo_today": demo_today()}
