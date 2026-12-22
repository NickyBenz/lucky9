from __future__ import annotations

from typing import Any

from app.errors import APIError, NotFoundError
from app.repositories import cars, work_orders
from app.services.car_service import mark_idle_after_detailing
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


def set_task(work_order_id: str, task_id: str, completed: bool) -> dict[str, Any]:
    wo = work_orders.get(work_order_id)
    if not wo:
        raise NotFoundError(f"Work order {work_order_id} was not found")
    if wo.get("status") != "open":
        raise APIError("Completed work orders are locked and cannot be edited")
    found = False
    for task in wo["tasks"]:
        if task["task_id"] == task_id:
            task["completed"] = completed
            task["completed_at"] = now_iso() if completed else None
            found = True
            break
    if not found:
        raise NotFoundError(f"Task {task_id} was not found on {work_order_id}")
    work_orders.save(wo)
    enriched = work_order_progress(wo)
    event_bus.publish("work_order.updated", {"work_order": enriched})
    return enriched


def complete_work_order(work_order_id: str) -> dict[str, Any]:
    wo = work_orders.get(work_order_id)
    if not wo:
        raise NotFoundError(f"Work order {work_order_id} was not found")
    if wo.get("status") == "complete":
        return {"ok": True, "work_order": work_order_progress(wo), "already_complete": True}
    progress = work_order_progress(wo)
    if not progress["can_complete"]:
        missing_tasks = [t["title"] for t in wo["tasks"] if not t.get("completed")]
        pending = [p["prompt"] for p in progress["photo_requests"] if p["status"] == "pending"]
        raise APIError(
            "Work order cannot be completed until all tasks are ticked and requested photo evidence is uploaded",
            details={"open_tasks": missing_tasks, "pending_photos": pending},
        )
    wo["status"] = "complete"
    wo["completed_at"] = now_iso()
    work_orders.save(wo)
    car = cars.get(wo["car_id"])
    if car and "clean" in (wo.get("reason") or "").lower():
        today = demo_today()
        from app.services.clock import add_days

        cars.patch(
            car["car_id"],
            {"last_cleaned_at": today, "next_clean_due": add_days(today, 7)},
        )
    updated_car = mark_idle_after_detailing(wo["car_id"], trigger="All detailer tasks complete")
    enriched = work_order_progress(wo)
    event_bus.publish("work_order.updated", {"work_order": enriched})
    event_bus.publish(
        "car.idle_after_detailing",
        {"car_id": wo["car_id"], "work_order_id": work_order_id, "car": updated_car},
    )
    return {"ok": True, "work_order": enriched, "car": updated_car}
