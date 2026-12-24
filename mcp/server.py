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
        "admin actions such as updating car status, requesting photo evidence, logging costs, and running rented cars."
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
    """Detailers and their current work orders."""
    return _dump(_request("GET", "/detailers"))


@mcp.tool()
def list_work_orders(car_id: str | None = None, detailer_id: str | None = None, status: str | None = None) -> str:
    """Work orders, checklist tasks and progress."""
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
    """Own-fleet, rented-car and combined margin summary for 2026-11 (November 2026) or 2026-12 (December 2026 MTD). Driver revenue is after Uber's cut."""
    return _dump(_request("GET", "/financials", params={"period": period}))


@mcp.tool()
def get_car_financials(car_id: str, period: str = "2026-11") -> str:
    """Revenue, cost lines, servicing, idle maintenance and margin for one car."""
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
    """Change a car between in_use, idle, and detailing. Moving to detailing creates/assigns a work order. Moving to in_use needs a driver. A detailing car goes to idle unless override is true."""
    resolved = _resolve_car_id(car_id)
    before = _request("GET", f"/cars/{resolved}")
    before_status = ((before.get("car") or {}).get("status")) if before.get("ok") is not False else None
    plate = ((before.get("car") or {}).get("plate")) if before.get("ok") is not False else None
    result = _request(
        "POST",
        f"/cars/{resolved}/update-status",
        json={"status": status, "driver_id": driver_id, "detailer_id": detailer_id, "override": override},
    )
    if result.get("ok") is False:
        result["action_pill"] = f"Could not update {resolved}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    car = result.get("car") or {}
    after = car.get("status") or status
    label = {
        "detailing": "In maintenance (detailing)",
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


@mcp.tool()
def request_photo_evidence(car_id: str, prompt: str) -> str:
    """Create a photo evidence request on the car's open work order with a custom prompt."""
    resolved = _resolve_car_id(car_id)
    result = _request("POST", f"/cars/{resolved}/photo-requests", json={"prompt": prompt, "requested_by": "admin"})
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
            "action_pill": f"Photo evidence requested for {resolved}: {req.get('prompt') or prompt}",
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
    """Create/assign a work order with checklist tasks (default weekly-clean checklist) to a detailer; car → detailing."""
    resolved = _resolve_car_id(car_id)
    before = _request("GET", f"/cars/{resolved}")
    before_status = ((before.get("car") or {}).get("status")) if before.get("ok") is not False else None
    result = _request(
        "POST",
        f"/cars/{resolved}/send-to-detailer",
        json={"detailer_id": detailer_id, "reason": reason or "Weekly clean", "tasks": tasks},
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


@mcp.tool()
def complete_work_order_task(work_order_id: str, task_id: str) -> str:
    """Mark a work-order task done if requested by admin."""
    result = _request("PATCH", f"/work-orders/{work_order_id}/tasks/{task_id}", json={"completed": True})
    if result.get("ok") is False:
        result["action_pill"] = f"Could not complete task {task_id}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    wo = result.get("work_order") or {}
    result.update(
        {
            "success": True,
            "work_order_id": work_order_id,
            "task_id": task_id,
            "car_id": wo.get("car_id"),
            "action_pill": f"Completed task {task_id} on {work_order_id}",
        }
    )
    return _dump(result)


@mcp.tool()
def complete_work_order(work_order_id: str) -> str:
    """Mark a work order done if requested by admin; car → idle (auto-idle rule)."""
    result = _request("POST", f"/work-orders/{work_order_id}/complete")
    if result.get("ok") is False:
        result["action_pill"] = f"Could not complete {work_order_id}: {result.get('error')}"
        result["success"] = False
        return _dump(result)
    wo = result.get("work_order") or {}
    car = result.get("car") or {}
    result.update(
        {
            "success": True,
            "work_order_id": work_order_id,
            "car_id": wo.get("car_id") or car.get("car_id"),
            "plate": car.get("plate") or wo.get("plate"),
            "to_status": "idle",
            "action_pill": f"Completed {work_order_id}; {wo.get('car_id')} → Idle — available to earn",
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
