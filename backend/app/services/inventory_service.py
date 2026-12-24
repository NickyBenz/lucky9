from __future__ import annotations

from typing import Any

from app.services.catalog import list_enriched_cars
from app.services.clock import demo_today, parse_date


def _match(car: dict[str, Any], filters: dict[str, Any]) -> bool:
    if not filters:
        return True
    mapping = {
        "make": "make",
        "model": "model",
        "year": "year",
        "colour": "colour",
        "status": "status",
        "detailer": "detailer_id",
        "detailer_id": "detailer_id",
        "driver": "assigned_driver_id",
        "driver_id": "assigned_driver_id",
    }
    for key, field in mapping.items():
        value = filters.get(key)
        if value in (None, "", []):
            continue
        car_value = car.get(field)
        if str(car_value).lower() != str(value).lower() and str(car_value) != str(value):
            return False
    q = (filters.get("q") or filters.get("search") or "").strip().lower()
    if q:
        hay = " ".join(
            str(car.get(k) or "")
            for k in ("car_id", "plate", "make", "model", "colour", "driver_name", "detailer_name", "location")
        ).lower()
        if q not in hay:
            return False
    if filters.get("clean_overdue") in (True, "true", "1", 1):
        if not car.get("clean_overdue"):
            return False
    if filters.get("service_overdue") in (True, "true", "1", 1):
        if not car.get("service_overdue"):
            return False
    if filters.get("clean_due") in (True, "true", "1", 1):
        today = parse_date(demo_today())
        due = parse_date(car["next_clean_due"])
        if due > today:
            return False
    if filters.get("service_due") in (True, "true", "1", 1):
        if not (car.get("service_overdue") or car.get("service_due_soon")):
            return False
    if filters.get("needs_attention") in (True, "true", "1", 1):
        if not car.get("needs_attention"):
            return False
    return True


SORT_FIELDS = {
    "car_id": "car_id",
    "plate": "plate",
    "make": "make",
    "model": "model",
    "year": "year",
    "odometer": "odometer_km",
    "odometer_km": "odometer_km",
    "status": "status",
    "next_clean_due": "next_clean_due",
    "next_service_due": "next_service_due",
    "service_due": "next_service_due",
    "clean_due": "next_clean_due",
    "location": "location",
}


def filter_cars(filters: dict[str, Any] | None = None, sort: str | None = None) -> list[dict[str, Any]]:
    cars = [c for c in list_enriched_cars() if _match(c, filters or {})]
    if sort:
        reverse = sort.startswith("-")
        key = sort[1:] if reverse else sort
        field = SORT_FIELDS.get(key, key)
        cars.sort(key=lambda c: (c.get(field) is None, c.get(field)), reverse=reverse)
    return cars


def inventory_stats(filters: dict[str, Any] | None = None) -> dict[str, Any]:
    cars = filter_cars(filters)
    counts = {"in_use": 0, "idle": 0, "detailing": 0, "pending": 0}
    for car in cars:
        counts[car["status"]] = counts.get(car["status"], 0) + 1
    overdue_clean = [c["car_id"] for c in cars if c.get("clean_overdue")]
    overdue_service = [c["car_id"] for c in cars if c.get("service_overdue")]
    due_soon_service = [c["car_id"] for c in cars if c.get("service_due_soon")]
    total = len(cars)
    earning_share = round((counts["in_use"] / total) * 100) if total else 0
    return {
        "total": total,
        "in_use": counts["in_use"],
        "idle": counts["idle"],
        "detailing": counts["detailing"],
        "pending": counts["pending"],
        "currently_earning": counts["in_use"],
        "idle_available": counts["idle"],
        "with_detailers": counts["detailing"] + counts["pending"],
        "overdue_cleaning": overdue_clean,
        "overdue_cleaning_count": len(overdue_clean),
        "overdue_service": overdue_service,
        "overdue_service_count": len(overdue_service),
        "service_due_soon": due_soon_service,
        "share_currently_earning_pct": earning_share,
        "share_currently_earning_note": "Share of fleet currently earning (illustrative)",
        "filters": filters or {},
        "demo_today": demo_today(),
    }
