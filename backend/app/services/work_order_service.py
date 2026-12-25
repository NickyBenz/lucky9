from __future__ import annotations

from typing import Any

from app.errors import APIError, NotFoundError
from app.repositories import cars, photo_requests, work_orders
from app.services.car_service import _task_doc, mark_detailing_after_reject, mark_idle_after_detailing, mark_pending_review
from app.services.photo_service import reopen_photos_after_reject
from app.services.catalog import work_order_progress
from app.services.clock import demo_today, now_iso
from app.services.event_bus import event_bus


def get_work_order(work_order_id: str) -> dict[str, Any]:
    wo = work_orders.get(work_order_id)
    if not wo:
        raise NotFoundError(f"Work order {work_order_id} was not found")
    return work_order_progress(wo)


def list_work_orders(car_id: str | None = None, detailer_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
    query: dict[str, Any] = {}
    if car_id:
        query["car_id"] = car_id
    if detailer_id:
        query["detailer_id"] = detailer_id
    if status:
        query["status"] = status
    from app.services.catalog import list_enriched_work_orders

    return list_enriched_work_orders(query)


def _open_order(work_order_id: str) -> dict[str, Any]:
    wo = work_orders.get(work_order_id)
    if not wo:
        raise NotFoundError(f"Work order {work_order_id} was not found")
    if wo.get("status") != "open":
        raise APIError("Completed work orders are locked and cannot be edited")
    return wo


def _task(wo: dict[str, Any], task_id: str) -> dict[str, Any]:
    for task in wo.get("tasks") or []:
        if task["task_id"] == task_id:
            if not task.get("status"):
                task["status"] = "done" if task.get("completed") else "in_maintenance"
            return task
    raise NotFoundError(f"Task {task_id} was not found on {wo['work_order_id']}")


def _publish(wo: dict[str, Any]) -> dict[str, Any]:
    enriched = work_order_progress(wo)
    event_bus.publish("work_order.updated", {"work_order": enriched})
    return enriched


def _car_status(wo: dict[str, Any]) -> str | None:
    car = cars.get(wo["car_id"])
    return car["status"] if car else None


def _all_done(wo: dict[str, Any]) -> bool:
    tasks = wo.get("tasks") or []
    return bool(tasks) and all((task.get("status") == "done") or task.get("completed") for task in tasks)


def set_task(work_order_id: str, task_id: str, completed: bool) -> dict[str, Any]:
    wo = _open_order(work_order_id)
    if completed and _car_status(wo) == "pending":
        raise APIError("This car is pending review and cannot be edited")
    task = _task(wo, task_id)
    if completed:
        task["status"] = "done"
        task["completed"] = True
        task["completed_at"] = now_iso()
    else:
        task["status"] = "in_maintenance"
        task["completed"] = False
        task["completed_at"] = None
    work_orders.save(wo)
    if completed and _all_done(wo):
        mark_pending_review(wo["car_id"])
    elif not completed and _car_status(wo) == "pending":
        mark_detailing_after_reject(wo["car_id"], "Task unchecked")
    return _publish(wo)


def add_task(work_order_id: str, title: str) -> dict[str, Any]:
    wo = _open_order(work_order_id)
    if _car_status(wo) == "pending":
        raise APIError("Reject the car before adding another task")
    title = title.strip()
    if not title:
        raise APIError("Task title is required")
    nums = []
    for task in wo.get("tasks") or []:
        try:
            nums.append(int(str(task["task_id"]).lstrip("T")))
        except ValueError:
            continue
    task_id = f"T{(max(nums) if nums else 0) + 1}"
    wo.setdefault("tasks", []).append(_task_doc(task_id, title))
    work_orders.save(wo)
    return _publish(wo)


def remove_task(work_order_id: str, task_id: str) -> dict[str, Any]:
    wo = _open_order(work_order_id)
    _task(wo, task_id)
    wo["tasks"] = [task for task in (wo.get("tasks") or []) if task["task_id"] != task_id]
    work_orders.save(wo)
    photo_requests.delete_for_task(work_order_id, task_id)
    if _all_done(wo):
        mark_pending_review(wo["car_id"])
    elif _car_status(wo) == "pending":
        mark_detailing_after_reject(wo["car_id"], "Task removed from pending review")
    return _publish(wo)


def sign_off_car(work_order_id: str, note: str | None = None) -> dict[str, Any]:
    wo = _open_order(work_order_id)
    if _car_status(wo) != "pending":
        raise APIError("The car must be pending before it can be signed off")
    wo["sign_off_note"] = (note or "").strip() or None
    return _finish(wo)


def reject_car(work_order_id: str, note: str | None = None) -> dict[str, Any]:
    wo = _open_order(work_order_id)
    if _car_status(wo) != "pending":
        raise APIError("Only a pending car can be rejected")
    note = (note or "").strip()
    if not note:
        raise APIError("A reject note is required")
    for task in wo.get("tasks") or []:
        task["status"] = "in_maintenance"
        task["completed"] = False
        task["completed_at"] = None
    wo["reject_note"] = note
    wo["sign_off_note"] = None
    work_orders.save(wo)
    reopen_photos_after_reject(work_order_id)
    car = mark_detailing_after_reject(wo["car_id"], f"Rejected: {note}")
    enriched = _publish(wo)
    event_bus.publish("car.rejected", {"car": car, "work_order": enriched, "note": note})
    return {"ok": True, "work_order": enriched, "car": car}


def _finish(wo: dict[str, Any]) -> dict[str, Any]:
    wo["status"] = "complete"
    wo["completed_at"] = now_iso()
    work_orders.save(wo)
    car = cars.get(wo["car_id"])
    from app.repositories import detailers

    detailer = detailers.get(wo["detailer_id"]) if wo.get("detailer_id") else None
    if car and ((detailer or {}).get("role") == "cleaner" or "clean" in (wo.get("reason") or "").lower()):
        today = demo_today()
        from app.services.clock import add_days

        cars.patch(car["car_id"], {"last_cleaned_at": today, "next_clean_due": add_days(today, 7)})
    updated_car = mark_idle_after_detailing(wo["car_id"], trigger="Servicing signed off")
    enriched = work_order_progress(wo)
    event_bus.publish("work_order.updated", {"work_order": enriched})
    event_bus.publish(
        "car.idle_after_detailing",
        {"car_id": wo["car_id"], "work_order_id": wo["work_order_id"], "car": updated_car},
    )
    return {"ok": True, "work_order": enriched, "car": updated_car}


def complete_work_order(work_order_id: str) -> dict[str, Any]:
    wo = work_orders.get(work_order_id)
    if not wo:
        raise NotFoundError(f"Work order {work_order_id} was not found")
    if wo.get("status") == "complete":
        return {"ok": True, "work_order": work_order_progress(wo), "already_complete": True}
    if not (wo.get("tasks") or []) and _car_status(wo) == "detailing":
        car = mark_pending_review(wo["car_id"], trigger="No tasks remaining; detailer sent the car back")
        enriched = _publish(wo)
        return {"ok": True, "work_order": enriched, "car": car}
    raise APIError("Sign off the pending car. The car returns to idle after the whole job is signed off.")
