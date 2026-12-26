from __future__ import annotations

import json
import os
import sys
from typing import Any

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000/api/v1").rstrip("/")
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8001"))

mcp = FastMCP(
    "Lucky9 Fleet MCP",
    instructions=(
        "Lucky9 fleet operations tools. Read live MongoDB-backed fleet state and take "
        "admin actions such as sending cars to servicing staff, adding or removing staff, adding or removing servicing tasks, "
        "requesting photo evidence, signing off or rejecting pending tasks, logging costs, and running rented cars."
    ),
    host=MCP_HOST,
    port=MCP_PORT,
)


def _headers() -> dict[str, str]:
    return {"X-Actor-Source": "ai_agent_mcp", "Content-Type": "application/json"}


def _request(method: str, path: str, **kwargs: Any) -> Any:
    url = f"{BACKEND_URL}{path}"
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.request(method, url, headers=_headers(), **kwargs)
    except httpx.HTTPError as exc:
        return {"ok": False, "error": f"Backend unreachable: {exc}"}
    try:
        payload = response.json()
    except json.JSONDecodeError:
        payload = {"raw": response.text}
    if response.status_code >= 400:
        err = payload.get("error") if isinstance(payload, dict) else None
        message = err.get("message") if isinstance(err, dict) else response.text
        return {
            "ok": False,
            "status_code": response.status_code,
            "error": message or "Request failed",
            "details": err.get("details") if isinstance(err, dict) else payload,
        }
    if isinstance(payload, dict) and "ok" not in payload:
        payload = {"ok": True, **payload}
    return payload


def _dump(data: Any) -> str:
    return json.dumps(data, default=str, ensure_ascii=False)


def _resolve_car_id(car_id: str) -> str:
    payload = _request("GET", f"/cars/{car_id}")
    if payload.get("ok") is False:
        # try listing and matching plate
        listing = _request("GET", "/cars")
        for car in listing.get("cars") or []:
            if car.get("car_id") == car_id or str(car.get("plate", "")).replace(" ", "").lower() == car_id.replace(" ", "").lower():
                return car["car_id"]
        return car_id
    car = payload.get("car") or {}
    return car.get("car_id") or car_id


@mcp.tool()
def list_cars(filters: dict[str, Any] | None = None, sort: str | None = None, group_by: str | None = None) -> str:
    """List cars with make, model, details, status, driver/detailer, location, and clean/service due dates."""
    params: dict[str, Any] = {}
    if filters:
        params.update({k: v for k, v in filters.items() if v not in (None, "")})
    if sort:
        params["sort"] = sort
    payload = _request("GET", "/cars", params=params)
    if group_by and payload.get("ok") is not False:
        grouped: dict[str, list] = {}
        for car in payload.get("cars") or []:
            key = str(car.get(group_by) or car.get(f"{group_by}_id") or "unknown")
            grouped.setdefault(key, []).append(car)
        payload["grouped"] = grouped
        payload["group_by"] = group_by
    return _dump(payload)


@mcp.tool()
def get_car(car_id: str) -> str:
    """Full record for one car, including status history. car_id may be an ID (L9-010) or plate (LX 1110)."""
    return _dump(_request("GET", f"/cars/{car_id}"))


@mcp.tool()
def get_inventory_stats(filters: dict[str, Any] | None = None) -> str:
    """Counts per status, overdue cleaning/service counts, and fleet totals. Optional filters match the Inventory dashboard."""
    params = {k: v for k, v in (filters or {}).items() if v not in (None, "")}
    return _dump(_request("GET", "/cars/stats", params=params))


@mcp.tool()
def list_detailers() -> str:
    """Servicing staff, each with a name and a role, plus their current cars and tasks."""
    return _dump(_request("GET", "/detailers"))


def _resolve_driver_id(driver_id: str) -> str:
    listing = _request("GET", "/drivers")
    needle = driver_id.strip().lower()
    for driver in listing.get("drivers") or []:
        if str(driver.get("driver_id") or "").lower() == needle or str(driver.get("display_name") or "").lower() == needle:
            return driver["driver_id"]
    return driver_id


@mcp.tool()
def list_drivers() -> str:
    """Own-fleet drivers with ID, name, and the car they are assigned to. Use this before putting a car in use."""
    return _dump(_request("GET", "/drivers"))


@mcp.tool()
def list_work_orders(car_id: str | None = None, detailer_id: str | None = None, status: str | None = None) -> str:
    """Servicing jobs with each task status: in maintenance, pending, or signed off."""
    params = {k: v for k, v in {"car_id": car_id, "detailer_id": detailer_id, "status": status}.items() if v}
    return _dump(_request("GET", "/work-orders", params=params))


@mcp.tool()
def list_photo_requests(car_id: str | None = None, status: str | None = None) -> str:
    """Photo evidence requests: pending / uploaded, requested by admin or at random."""
    params = {k: v for k, v in {"car_id": car_id, "status": status}.items() if v}
    return _dump(_request("GET", "/photo-requests", params=params))


@mcp.tool()
def get_fleet_telemetry() -> str:
    """Current status per car; latest speed/location for cars in use (telemetry values are simulated)."""
    return _dump(_request("GET", "/telemetry"))


@mcp.tool()
def get_margins_summary(period: str = "2026-11") -> str:
    """Own-fleet, rented-car and combined margin. period can be mtd, ytd, a month like 2026-11, or a year like 2026 or 2025. Driver revenue is after Uber's cut."""
    return _dump(_request("GET", "/financials", params={"period": period}))


@mcp.tool()
def get_car_financials(car_id: str, period: str = "2026-11") -> str:
    """Revenue, cost lines, servicing, idle maintenance and margin for one car. period can be mtd, ytd, a month like 2026-11, or a year like 2026."""
    resolved = _resolve_car_id(car_id)
    return _dump(_request("GET", f"/financials/{resolved}", params={"period": period}))


@mcp.tool()
def update_car_status(
    car_id: str,
    status: str,
    driver_id: str | None = None,
    detailer_id: str | None = None,
    override: bool = False,
) -> str:
    """Change a car between in_use, idle, and detailing. Moving to detailing creates/assigns a work order. Moving to in_use needs a driver ID or driver name. A detailing car goes to idle unless override is true."""
    resolved = _resolve_car_id(car_id)
    chosen_driver = _resolve_driver_id(driver_id) if driver_id else None
    chosen_detailer = _resolve_detailer_id(detailer_id) if detailer_id else None
    before = _request("GET", f"/cars/{resolved}")
    before_status = ((before.get("car") or {}).get("status")) if before.get("ok") is not False else None
    plate = ((before.get("car") or {}).get("plate")) if before.get("ok") is not False else None
    result = _request(
        "POST",
        f"/cars/{resolved}/update-status",
        json={"status": status, "driver_id": chosen_driver, "detailer_id": chosen_detailer, "override": override},
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not update {resolved}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    car = result.get("car") or {}
    after = car.get("status") or status
    label = {
        "detailing": "In maintenance (detailing)",
        "pending": "Pending",
        "idle": "Idle — available to earn",
        "in_use": "Currently being used",
    }.get(after, after)
    result.update(
        {
            "success": True,
            "car_id": resolved,
            "plate": car.get("plate") or plate,
            "from_status": result.get("from_status") or before_status,
            "to_status": after,
            "work_order_id": (result.get("work_order") or {}).get("work_order_id") or car.get("active_work_order_id"),
            "action_pill": f"Updated {resolved} → {label}",
        }
    )
    return _dump(result)


def _resolve_detailer_id(detailer_id: str) -> str:
    listing = _request("GET", "/detailers")
    needle = detailer_id.strip().lower()
    roster = listing.get("detailers") or []
    for detailer in roster:
        if str(detailer.get("detailer_id") or "").lower() == needle or str(detailer.get("display_name") or "").lower() == needle:
            return detailer["detailer_id"]
    role_matches = [
        detailer
        for detailer in roster
        if needle in {str(detailer.get("role") or "").lower(), str(detailer.get("role_label") or "").lower()}
    ]
    if len(role_matches) == 1:
        return role_matches[0]["detailer_id"]
    return detailer_id


def _open_servicing_job(car_id: str | None = None, work_order_id: str | None = None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if work_order_id:
        payload = _request("GET", f"/work-orders/{work_order_id}")
        if payload.get("ok") is False:
            return None, payload
        return payload.get("work_order") or {}, None
    if not car_id:
        return None, {"ok": False, "error": "Name the car or the work order"}
    resolved = _resolve_car_id(car_id)
    car = _request("GET", f"/cars/{resolved}")
    if car.get("ok") is False:
        return None, car
    wo_id = (car.get("car") or {}).get("active_work_order_id")
    if not wo_id:
        return None, {"ok": False, "error": f"{resolved} is not in servicing"}
    payload = _request("GET", f"/work-orders/{wo_id}")
    if payload.get("ok") is False:
        return None, payload
    return payload.get("work_order") or {}, None


def _resolve_task(order: dict[str, Any], task_id: str | None = None, task: str | None = None) -> tuple[dict[str, Any] | None, str | None]:
    tasks = order.get("tasks") or []
    if task_id:
        for item in tasks:
            if item.get("task_id") == task_id:
                return item, None
    needle = (task or task_id or "").strip().lower()
    if needle:
        exact = [item for item in tasks if str(item.get("title") or "").lower() == needle]
        partial = [item for item in tasks if needle in str(item.get("title") or "").lower()]
        matches = exact or partial
        if len(matches) == 1:
            return matches[0], None
        if len(matches) > 1:
            titles = ", ".join(item.get("title") or item.get("task_id") for item in matches)
            return None, f"Several tasks match '{task or task_id}': {titles}"
    if not needle and len(tasks) == 1:
        return tasks[0], None
    titles = ", ".join(f"{item.get('task_id')} {item.get('title')} ({item.get('status')})" for item in tasks)
    return None, f"Name the task. Current tasks: {titles}"


@mcp.tool()
def request_photo_evidence(car_id: str, prompt: str, task_id: str | None = None, task: str | None = None) -> str:
    """Request photo evidence for a task on a pending car. Identify the task by task_id or title."""
    resolved = _resolve_car_id(car_id)
    order, error = _open_servicing_job(car_id=resolved)
    if error:
        error["action_pill"] = f"Could not request photo evidence for {resolved}: {error.get('error')}"
        error["success"] = False
        return _dump(error)
    chosen, task_error = _resolve_task(order or {}, task_id=task_id, task=task)
    if task_error:
        return _dump({"ok": False, "success": False, "error": task_error, "action_pill": f"Could not request photo evidence for {resolved}: {task_error}"})
    result = _request(
        "POST",
        f"/cars/{resolved}/photo-requests",
        json={"prompt": prompt, "requested_by": "admin", "task_id": chosen["task_id"]},
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not request photo evidence for {resolved}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    req = result.get("photo_request") or {}
    result.update(
        {
            "success": True,
            "car_id": resolved,
            "request_id": req.get("request_id"),
            "work_order_id": req.get("work_order_id"),
            "task_id": req.get("task_id") or chosen["task_id"],
            "action_pill": f"Photo evidence requested for {resolved}: {req.get('prompt') or prompt}",
        }
    )
    return _dump(result)


@mcp.tool()
def simulate_random_photo_check() -> str:
    """Request photo evidence at random for one task on a pending car."""
    result = _request("POST", "/photo-requests/simulate-random")
    if result.get("ok") is False:
        result["action_pill"] = f"Could not run a random photo check: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    req = result.get("photo_request") or {}
    result.update(
        {
            "success": True,
            "car_id": req.get("car_id"),
            "request_id": req.get("request_id"),
            "work_order_id": req.get("work_order_id"),
            "task_id": req.get("task_id"),
            "action_pill": f"Random photo check requested for {req.get('car_id')}: {req.get('prompt')}",
        }
    )
    return _dump(result)


@mcp.tool()
def assign_detailer_work_order(
    car_id: str,
    detailer_id: str,
    reason: str | None = None,
    tasks: list[str] | None = None,
) -> str:
    """Send a car to a servicing staff member with a task list. Identify them by name, ID, or role if only one person has that role."""
    resolved = _resolve_car_id(car_id)
    chosen_detailer = _resolve_detailer_id(detailer_id)
    before = _request("GET", f"/cars/{resolved}")
    before_status = ((before.get("car") or {}).get("status")) if before.get("ok") is not False else None
    result = _request(
        "POST",
        f"/cars/{resolved}/send-to-detailer",
        json={"detailer_id": chosen_detailer, "reason": reason or "Servicing", "tasks": tasks},
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not assign {resolved}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    car = result.get("car") or {}
    wo = result.get("work_order") or {}
    result.update(
        {
            "success": True,
            "car_id": resolved,
            "plate": car.get("plate"),
            "from_status": before_status,
            "to_status": "detailing",
            "work_order_id": wo.get("work_order_id"),
            "action_pill": f"Updated {resolved} → In maintenance (detailing)",
        }
    )
    return _dump(result)


def _servicing_action(
    *,
    car_id: str | None,
    work_order_id: str | None,
    task_id: str | None,
    task: str | None,
    method: str,
    path_suffix: str,
    fail_label: str,
    ok_label: str,
    json_body: dict[str, Any] | None = None,
) -> str:
    order, error = _open_servicing_job(car_id=car_id, work_order_id=work_order_id)
    if error:
        error["success"] = False
        error["action_pill"] = f"{fail_label}: {error.get('error')}"
        return _dump(error)
    chosen, task_error = _resolve_task(order or {}, task_id=task_id, task=task)
    if task_error:
        return _dump({"ok": False, "success": False, "error": task_error, "action_pill": f"{fail_label}: {task_error}"})
    wo_id = (order or {}).get("work_order_id")
    kwargs = {"json": json_body} if json_body is not None else {}
    result = _request(method, f"/work-orders/{wo_id}/tasks/{chosen['task_id']}{path_suffix}", **kwargs)
    if result.get("ok") is False:
        result["action_pill"] = f"{fail_label}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    wo = result.get("work_order") or {}
    result.update(
        {
            "success": True,
            "work_order_id": wo_id,
            "task_id": chosen["task_id"],
            "car_id": wo.get("car_id") or (order or {}).get("car_id"),
            "action_pill": f"{ok_label}: {chosen.get('title')}",
        }
    )
    return _dump(result)


@mcp.tool()
def add_detailer(display_name: str, role: str, default_tasks: list[str] | None = None) -> str:
    """Add a servicing staff member with any role name. Optional default_tasks are used when a car is sent to them."""
    result = _request("POST", "/detailers", json={"display_name": display_name, "role": role, "default_tasks": default_tasks})
    if result.get("ok") is False:
        result["action_pill"] = f"Could not add {display_name}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    detailer = result.get("detailer") or {}
    result.update(
        {
            "success": True,
            "detailer_id": detailer.get("detailer_id"),
            "action_pill": f"Added {detailer.get('display_name') or display_name} · {detailer.get('role_label') or role}",
        }
    )
    return _dump(result)


@mcp.tool()
def remove_detailer(detailer_id: str) -> str:
    """Remove a servicing staff member by name or ID. They must have no cars in servicing."""
    resolved = _resolve_detailer_id(detailer_id)
    result = _request("DELETE", f"/detailers/{resolved}")
    if result.get("ok") is False:
        result["action_pill"] = f"Could not remove {detailer_id}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    result.update({"success": True, "detailer_id": resolved, "action_pill": f"Removed {detailer_id}"})
    return _dump(result)


@mcp.tool()
def complete_work_order_task(
    work_order_id: str | None = None,
    task_id: str | None = None,
    car_id: str | None = None,
    task: str | None = None,
) -> str:
    """Mark a servicing task done. When every task is done, the car becomes pending."""
    return _servicing_action(
        car_id=car_id,
        work_order_id=work_order_id,
        task_id=task_id,
        task=task,
        method="PATCH",
        path_suffix="",
        fail_label="Could not mark the task done",
        ok_label="Marked done",
        json_body={"completed": True},
    )


@mcp.tool()
def sign_off_car(car_id: str | None = None, work_order_id: str | None = None, note: str | None = None) -> str:
    """Sign off a pending car. The note is optional. The car returns to idle."""
    order, error = _open_servicing_job(car_id=car_id, work_order_id=work_order_id)
    if error:
        error["success"] = False
        error["action_pill"] = f"Could not sign off the car: {error.get('error')}"
        return _dump(error)
    wo_id = (order or {}).get("work_order_id")
    result = _request("POST", f"/work-orders/{wo_id}/sign-off", json={"note": note})
    if result.get("ok") is False:
        result["action_pill"] = f"Could not sign off the car: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    result.update(
        {
            "success": True,
            "work_order_id": wo_id,
            "car_id": (order or {}).get("car_id"),
            "to_status": "idle",
            "action_pill": f"Signed off {(order or {}).get('car_id')}",
        }
    )
    return _dump(result)


@mcp.tool()
def reject_car(note: str, car_id: str | None = None, work_order_id: str | None = None) -> str:
    """Reject a pending car and send it back to servicing. A note is required."""
    order, error = _open_servicing_job(car_id=car_id, work_order_id=work_order_id)
    if error:
        error["success"] = False
        error["action_pill"] = f"Could not reject the car: {error.get('error')}"
        return _dump(error)
    wo_id = (order or {}).get("work_order_id")
    result = _request("POST", f"/work-orders/{wo_id}/reject", json={"note": note})
    if result.get("ok") is False:
        result["action_pill"] = f"Could not reject the car: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    result.update(
        {
            "success": True,
            "work_order_id": wo_id,
            "car_id": (order or {}).get("car_id"),
            "to_status": "detailing",
            "action_pill": f"Rejected {(order or {}).get('car_id')}",
        }
    )
    return _dump(result)


@mcp.tool()
def add_work_order_task(title: str, work_order_id: str | None = None, car_id: str | None = None) -> str:
    """Add a task to an open servicing job. Identify the job by car ID, plate, or work order ID."""
    order, error = _open_servicing_job(car_id=car_id, work_order_id=work_order_id)
    if error:
        error["success"] = False
        error["action_pill"] = f"Could not add task: {error.get('error')}"
        return _dump(error)
    wo_id = (order or {}).get("work_order_id")
    result = _request("POST", f"/work-orders/{wo_id}/tasks", json={"title": title})
    if result.get("ok") is False:
        result["action_pill"] = f"Could not add task: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    result.update(
        {
            "success": True,
            "work_order_id": wo_id,
            "car_id": (order or {}).get("car_id"),
            "action_pill": f"Added task to {(order or {}).get('car_id') or wo_id}: {title}",
        }
    )
    return _dump(result)


@mcp.tool()
def remove_work_order_task(
    car_id: str | None = None,
    work_order_id: str | None = None,
    task_id: str | None = None,
    task: str | None = None,
) -> str:
    """Remove a task from an open servicing job. Identify the car and the task by name."""
    return _servicing_action(
        car_id=car_id,
        work_order_id=work_order_id,
        task_id=task_id,
        task=task,
        method="DELETE",
        path_suffix="",
        fail_label="Could not remove task",
        ok_label="Removed task",
    )


@mcp.tool()
def complete_work_order(work_order_id: str) -> str:
    """Servicing jobs finish only when a pending car is signed off. This call explains that rule."""
    result = _request("POST", f"/work-orders/{work_order_id}/complete")
    if result.get("ok") is False:
        result["action_pill"] = f"Could not complete {work_order_id}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    wo = result.get("work_order") or {}
    car = result.get("car") or {}
    to_status = car.get("status") or ("pending" if not (wo.get("tasks") or []) else "idle")
    label = {
        "detailing": "In maintenance (detailing)",
        "pending": "Pending review",
        "idle": "Idle — available to earn",
        "in_use": "Currently being used",
    }.get(to_status, to_status)
    car_id = wo.get("car_id") or car.get("car_id")
    result.update(
        {
            "success": True,
            "work_order_id": work_order_id,
            "car_id": car_id,
            "plate": car.get("plate") or wo.get("plate"),
            "to_status": to_status,
            "action_pill": f"Updated {car_id} → {label}",
        }
    )
    return _dump(result)


@mcp.tool()
def log_car_cost(
    car_id: str,
    category: str,
    amount_hkd: float,
    date: str | None = None,
    note: str | None = None,
) -> str:
    """Record a servicing, cleaning, repair, idle_maintenance, insurance, or other_operating cost against a car."""
    resolved = _resolve_car_id(car_id)
    result = _request(
        "POST",
        "/financials/costs",
        json={"car_id": resolved, "category": category, "amount_hkd": amount_hkd, "date": date, "note": note, "period": "2026-12"},
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not log cost for {resolved}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    amount = int(amount_hkd) if float(amount_hkd).is_integer() else amount_hkd
    result.update(
        {
            "success": True,
            "car_id": resolved,
            "action_pill": f"Logged {amount:,} HKD {category} cost for {resolved}",
        }
    )
    return _dump(result)


@mcp.tool()
def update_inventory_view(
    sort: str | None = None,
    group_by: str | None = None,
    filters: dict[str, Any] | None = None,
    flag_overdue: bool | None = None,
) -> str:
    """Sort, group, filter, or flag overdue cars in the Inventory table from chat."""
    result = _request(
        "POST",
        "/inventory/view",
        json={"sort": sort, "group_by": group_by, "filters": filters, "flag_overdue": flag_overdue},
    )
    if result.get("ok") is False:
        result["success"] = False
        return _dump(result)
    bits = []
    if sort:
        bits.append(f"sorted by {sort}")
    if group_by:
        bits.append(f"grouped by {group_by}")
    if filters:
        bits.append("filters applied")
    if flag_overdue:
        bits.append("overdue cars flagged")
    result.update(
        {
            "success": True,
            "ui_action": result.get("ui_action"),
            "action_pill": "Updated inventory view" + (f" ({', '.join(bits)})" if bits else ""),
        }
    )
    return _dump(result)


def _resolve_rental_id(rental_id: str) -> str:
    payload = _request("GET", f"/rentals/{rental_id}")
    if payload.get("ok") is False:
        listing = _request("GET", "/rentals")
        needle = rental_id.replace(" ", "").lower()
        for rental in listing.get("rentals") or []:
            if rental.get("rental_id") == rental_id or str(rental.get("plate", "")).replace(" ", "").lower() == needle:
                return rental["rental_id"]
        return rental_id
    rental = payload.get("rental") or {}
    return rental.get("rental_id") or rental_id


@mcp.tool()
def list_rentals(status: str | None = None, period: str | None = None) -> str:
    """List rented cars and drivers: owner, plate, driver, start and end, time left, rent, fuel, tolls, driver revenue after Uber's cut, Lucky9 share, margin and status."""
    params = {k: v for k, v in {"status": status, "period": period}.items() if v}
    return _dump(_request("GET", "/rentals", params=params))


@mcp.tool()
def get_rental(rental_id: str) -> str:
    """Full record for one rental. rental_id may be an ID (RENT-001) or plate (RX 2201)."""
    resolved = _resolve_rental_id(rental_id)
    return _dump(_request("GET", f"/rentals/{resolved}"))


@mcp.tool()
def create_rental(
    owner_name: str,
    plate: str,
    driver_name: str,
    starts_at: str,
    ends_at: str,
    rent_hkd: float,
    make: str | None = None,
    model: str | None = None,
    year: int | None = None,
    colour: str | None = None,
) -> str:
    """Start a rental of an outside owner's car and driver. starts_at and ends_at are Hong Kong date-times. rent_hkd is the rent paid to the owner."""
    result = _request(
        "POST",
        "/rentals",
        json={
            "owner_name": owner_name,
            "plate": plate,
            "driver_name": driver_name,
            "starts_at": starts_at,
            "ends_at": ends_at,
            "rent_hkd": rent_hkd,
            "make": make,
            "model": model,
            "year": year,
            "colour": colour,
        },
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not start rental for {plate}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    rental = result.get("rental") or {}
    result.update(
        {
            "success": True,
            "rental_id": rental.get("rental_id"),
            "plate": rental.get("plate") or plate,
            "action_pill": f"Started {rental.get('rental_id')} · {rental.get('plate') or plate} with {rental.get('driver_name') or driver_name}",
        }
    )
    return _dump(result)


@mcp.tool()
def log_rental_entry(
    rental_id: str,
    kind: str,
    amount_hkd: float,
    date: str | None = None,
    note: str | None = None,
) -> str:
    """Log driver revenue after Uber's cut, fuel, tolls, or another cost against a rental. kind is revenue, fuel, tolls or cost."""
    resolved = _resolve_rental_id(rental_id)
    result = _request(
        "POST",
        f"/rentals/{resolved}/entries",
        json={"kind": kind, "amount_hkd": amount_hkd, "date": date, "note": note},
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not log {kind} on {resolved}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    amount = int(amount_hkd) if float(amount_hkd).is_integer() else amount_hkd
    labels = {"revenue": "driver revenue", "fuel": "fuel", "tolls": "tolls", "cost": "cost"}
    result.update(
        {
            "success": True,
            "rental_id": resolved,
            "action_pill": f"Logged {amount:,} HKD {labels.get(kind, kind)} on {resolved}",
        }
    )
    return _dump(result)


@mcp.tool()
def update_rental(
    rental_id: str,
    ends_at: str | None = None,
    end: bool = False,
    ended_at: str | None = None,
) -> str:
    """Extend a rental to a new end time, or end it. Pass ends_at to extend, or end=true to end."""
    resolved = _resolve_rental_id(rental_id)
    result = _request(
        "POST",
        f"/rentals/{resolved}/update",
        json={"ends_at": ends_at, "end": end, "ended_at": ended_at},
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not update {resolved}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    rental = result.get("rental") or {}
    if end or rental.get("status") == "ended":
        pill = f"Ended {resolved}"
    else:
        pill = f"Extended {resolved} to {rental.get('ends_at') or ends_at}"
    result.update({"success": True, "rental_id": resolved, "action_pill": pill})
    return _dump(result)


def main() -> None:
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    if "--stdio" in sys.argv or transport == "stdio":
        mcp.run(transport="stdio")
        return
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
