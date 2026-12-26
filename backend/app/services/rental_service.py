from __future__ import annotations

from datetime import datetime
from typing import Any

from flask import current_app

from app.auth.middleware import actor_source
from app.errors import APIError, ConflictError, NotFoundError
from app.repositories import cars, rentals
from app.services.clock import demo_now, demo_today, parse_datetime
from app.services.event_bus import event_bus

ENTRY_KINDS = {"revenue", "fuel", "tolls", "cost"}
STATUS_LABELS = {
    "booked": "Booked",
    "running": "Running",
    "past_end": "Past end time",
    "ended": "Ended",
}

RENTAL_ROUTES = {
    "RENT-001": [
        {"lat": 22.2783, "lng": 114.1747, "label": "Wan Chai", "speed_kmh": 22},
        {"lat": 22.2804, "lng": 114.1821, "label": "Causeway Bay", "speed_kmh": 18},
        {"lat": 22.2819, "lng": 114.1582, "label": "Central", "speed_kmh": 26},
        {"lat": 22.2855, "lng": 114.1577, "label": "Sheung Wan", "speed_kmh": 20},
        {"lat": 22.2783, "lng": 114.1747, "label": "Wan Chai", "speed_kmh": 19},
    ],
    "RENT-002": [
        {"lat": 22.3820, "lng": 114.1880, "label": "Sha Tin", "speed_kmh": 34},
        {"lat": 22.3712, "lng": 114.1786, "label": "Tai Wai", "speed_kmh": 28},
        {"lat": 22.3370, "lng": 114.1740, "label": "Kowloon Tong", "speed_kmh": 24},
        {"lat": 22.3193, "lng": 114.1694, "label": "Mong Kok", "speed_kmh": 16},
        {"lat": 22.3820, "lng": 114.1880, "label": "Sha Tin", "speed_kmh": 30},
    ],
}


def company_share_rate() -> float:
    try:
        return float(current_app.config.get("COMPANY_SHARE", 0.30))
    except RuntimeError:
        return 0.30


def company_share_note() -> str:
    pct = int(round(company_share_rate() * 100))
    return (
        f"Illustrative company share of {pct}% of driver revenue after Uber's cut "
        "— actual % to be confirmed"
    )


def _norm_plate(plate: str) -> str:
    return (plate or "").replace(" ", "").lower()


def _parse(value: str, field: str) -> datetime:
    try:
        return parse_datetime(value)
    except (TypeError, ValueError) as exc:
        raise APIError(f"{field} must be a date or date-time") from exc


def _period_of(starts_at: str) -> str:
    return starts_at[:7]


def _effective_end(doc: dict[str, Any]) -> datetime:
    if doc.get("ended_at"):
        return _parse(doc["ended_at"], "ended_at")
    return _parse(doc["ends_at"], "ends_at")


def _status(doc: dict[str, Any], now: datetime | None = None) -> str:
    now = now or demo_now()
    if doc.get("ended_at"):
        return "ended"
    start = _parse(doc["starts_at"], "starts_at")
    end = _parse(doc["ends_at"], "ends_at")
    if now < start:
        return "booked"
    if now > end:
        return "past_end"
    return "running"


def _time_left_label(doc: dict[str, Any], status: str, now: datetime) -> str:
    start = _parse(doc["starts_at"], "starts_at")
    end = _parse(doc["ends_at"], "ends_at")
    if status == "ended":
        return "Ended"
    if status == "booked":
        delta = start - now
        hours = max(int(delta.total_seconds() // 3600), 0)
        if hours < 24:
            return f"Starts in {hours}h"
        return f"Starts in {hours // 24}d"
    if status == "past_end":
        delta = now - end
        hours = max(int(delta.total_seconds() // 3600), 0)
        if hours < 24:
            return f"Overdue by {hours}h"
        return f"Overdue by {hours // 24}d"
    delta = end - now
    hours = max(int(delta.total_seconds() // 3600), 0)
    if hours < 24:
        return f"{hours}h left"
    days = hours // 24
    rem = hours % 24
    return f"{days}d {rem}h left" if rem else f"{days}d left"


def _sum_kind(doc: dict[str, Any], kind: str) -> float:
    return sum(float(e.get("amount_hkd") or 0) for e in doc.get("entries") or [] if e.get("kind") == kind)


def enrich_rental(doc: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    now = now or demo_now()
    status = _status(doc, now)
    driver_revenue = round(_sum_kind(doc, "revenue"))
    fuel = round(_sum_kind(doc, "fuel"))
    tolls = round(_sum_kind(doc, "tolls"))
    other_costs = round(_sum_kind(doc, "cost"))
    rent = round(float(doc.get("rent_hkd") or 0))
    rate = company_share_rate()
    share = round(driver_revenue * rate)
    total_costs = rent + fuel + tolls + other_costs
    margin = share - total_costs
    live = status in {"running", "past_end"}
    out = dict(doc)
    out.update(
        {
            "status": status,
            "status_label": STATUS_LABELS[status],
            "time_left_label": _time_left_label(doc, status, now),
            "period": _period_of(doc["starts_at"]),
            "driver_revenue": driver_revenue,
            "fuel": fuel,
            "tolls": tolls,
            "other_costs": other_costs,
            "rent_hkd": rent,
            "company_share": share,
            "company_share_rate": rate,
            "company_costs": total_costs,
            "margin": margin,
            "margin_pct": round(margin / share, 4) if share else None,
            "break_even_driver_revenue": round(total_costs / rate) if rate else None,
            "revenue_still_needed": max(round(total_costs / rate) - driver_revenue, 0) if rate else None,
            "location_live": live,
            "location_note": None if live else "Last known — not live",
            "on_map": live,
            "rented": True,
            "speed_kmh": doc.get("speed_kmh") if live else None,
            "company_share_note": company_share_note(),
            "demo_today": demo_today(),
        }
    )
    return out


def list_rentals(status: str | None = None, period: str | None = None) -> list[dict[str, Any]]:
    now = demo_now()
    rows = [enrich_rental(doc, now) for doc in rentals.list_all()]
    if status:
        rows = [r for r in rows if r["status"] == status]
    if period:
        from app.repositories.financial_periods import list_all as list_financial_rows
        from app.services.clock import demo_today
        from app.services.periods import resolve_period

        months = set(resolve_period(period, sorted({row["period"] for row in list_financial_rows()}), demo_today())["months"])
        rows = [r for r in rows if (r.get("starts_at") or "")[:7] in months]
    return rows


def get_rental(rental_id: str) -> dict[str, Any]:
    doc = _require_rental(rental_id)
    return enrich_rental(doc)


def find_rental(identifier: str) -> dict[str, Any] | None:
    if not identifier:
        return None
    raw = identifier.strip()
    doc = rentals.get(raw.upper()) if raw.upper().startswith("RENT-") else rentals.get(raw)
    if doc:
        return doc
    needle = _norm_plate(raw)
    for item in rentals.list_all():
        if _norm_plate(item.get("plate") or "") == needle:
            return item
        if (item.get("rental_id") or "").lower() == raw.lower():
            return item
    return None


def is_rented_identifier(identifier: str) -> bool:
    return find_rental(identifier) is not None


def refuse_if_rented(identifier: str) -> None:
    rental = find_rental(identifier)
    if not rental:
        return
    raise APIError(
        f"{rental['rental_id']} ({rental['plate']}) is a rented car and does not go to a detailer"
    )


def _require_rental(rental_id: str) -> dict[str, Any]:
    doc = find_rental(rental_id)
    if not doc:
        raise NotFoundError(f"Rental {rental_id} was not found")
    return doc


def _assert_no_overlap(plate: str, starts_at: str, ends_at: str, ignore_id: str | None = None) -> None:
    start = _parse(starts_at, "starts_at")
    end = _parse(ends_at, "ends_at")
    if end <= start:
        raise APIError("ends_at must be after starts_at")
    needle = _norm_plate(plate)
    own = cars.get_by_plate(plate)
    if own:
        raise ConflictError(f"Plate {plate} belongs to own-fleet car {own['car_id']}")
    for item in rentals.list_all():
        if ignore_id and item["rental_id"] == ignore_id:
            continue
        if _norm_plate(item.get("plate") or "") != needle:
            continue
        other_start = _parse(item["starts_at"], "starts_at")
        other_end = _effective_end(item)
        if start < other_end and other_start < end:
            raise ConflictError(
                f"{plate} is already rented as {item['rental_id']} from {item['starts_at']} to {item.get('ended_at') or item['ends_at']}"
            )


def _default_location() -> dict[str, Any]:
    return {
        "location": "Hong Kong",
        "lat": 22.3193,
        "lng": 114.1694,
        "speed_kmh": 18,
        "telemetry_updated_at": None,
        "telemetry_index": 0,
        "route": [
            {"lat": 22.3193, "lng": 114.1694, "label": "Mong Kok", "speed_kmh": 16},
            {"lat": 22.2976, "lng": 114.1722, "label": "Tsim Sha Tsui", "speed_kmh": 22},
            {"lat": 22.2819, "lng": 114.1582, "label": "Central", "speed_kmh": 20},
            {"lat": 22.3104, "lng": 114.2260, "label": "Kwun Tong", "speed_kmh": 26},
            {"lat": 22.3193, "lng": 114.1694, "label": "Mong Kok", "speed_kmh": 18},
        ],
    }


def _publish(rental: dict[str, Any]) -> dict[str, Any]:
    event_bus.publish("rental.updated", {"rental": rental})
    return rental


def create_rental(
    *,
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
    owner_phone: str | None = None,
    driver_phone: str | None = None,
) -> dict[str, Any]:
    if not owner_name.strip() or not driver_name.strip() or not plate.strip():
        raise APIError("owner_name, driver_name and plate are required")
    if rent_hkd <= 0:
        raise APIError("rent_hkd must be greater than 0")
    start = _parse(starts_at, "starts_at")
    end = _parse(ends_at, "ends_at")
    _assert_no_overlap(plate.strip(), start.isoformat(), end.isoformat())
    loc = _default_location()
    doc = {
        "rental_id": rentals.next_id(),
        "owner_name": owner_name.strip(),
        "owner_phone": owner_phone,
        "plate": plate.strip(),
        "make": (make or "Unknown").strip(),
        "model": (model or "Unknown").strip(),
        "year": year,
        "colour": colour,
        "driver_name": driver_name.strip(),
        "driver_phone": driver_phone,
        "starts_at": start.isoformat(),
        "ends_at": end.isoformat(),
        "ended_at": None,
        "rent_hkd": round(float(rent_hkd)),
        "entries": [],
        "created_at": demo_now().isoformat(),
        "created_by": actor_source(),
        **loc,
    }
    rentals.insert(doc)
    return _publish(enrich_rental(doc))


def log_entry(
    rental_id: str,
    kind: str,
    amount_hkd: float,
    date: str | None = None,
    note: str | None = None,
) -> dict[str, Any]:
    if kind not in ENTRY_KINDS:
        raise APIError("kind must be revenue, fuel, tolls or cost")
    if amount_hkd <= 0:
        raise APIError("amount_hkd must be greater than 0")
    doc = _require_rental(rental_id)
    if doc.get("ended_at"):
        raise APIError(f"{doc['rental_id']} has ended and cannot take new entries")
    entry = {
        "entry_id": rentals.next_entry_id(doc),
        "kind": kind,
        "amount_hkd": round(float(amount_hkd)),
        "date": (date or demo_today())[:10],
        "note": note,
        "logged_at": demo_now().isoformat(),
        "source": actor_source(),
    }
    doc.setdefault("entries", []).append(entry)
    rentals.save(doc)
    rental = _publish(enrich_rental(doc))
    return {"ok": True, "entry": entry, "rental": rental}


def delete_entry(rental_id: str, entry_id: str) -> dict[str, Any]:
    doc = _require_rental(rental_id)
    entries = doc.get("entries") or []
    kept = [e for e in entries if e.get("entry_id") != entry_id]
    if len(kept) == len(entries):
        raise NotFoundError(f"Entry {entry_id} was not found on {doc['rental_id']}")
    doc["entries"] = kept
    rentals.save(doc)
    rental = _publish(enrich_rental(doc))
    return {"ok": True, "rental": rental}


def extend_rental(rental_id: str, ends_at: str) -> dict[str, Any]:
    doc = _require_rental(rental_id)
    if doc.get("ended_at"):
        raise APIError(f"{doc['rental_id']} has ended and cannot be extended")
    new_end = _parse(ends_at, "ends_at")
    current_end = _parse(doc["ends_at"], "ends_at")
    if new_end <= current_end:
        raise APIError("The new end time must be after the current end time")
    _assert_no_overlap(doc["plate"], doc["starts_at"], new_end.isoformat(), ignore_id=doc["rental_id"])
    doc["ends_at"] = new_end.isoformat()
    rentals.save(doc)
    return _publish(enrich_rental(doc))


def end_rental(rental_id: str, ended_at: str | None = None) -> dict[str, Any]:
    doc = _require_rental(rental_id)
    if doc.get("ended_at"):
        return enrich_rental(doc)
    stamp = _parse(ended_at, "ended_at") if ended_at else demo_now()
    start = _parse(doc["starts_at"], "starts_at")
    if stamp < start:
        raise APIError("A rental cannot end before it starts")
    doc["ended_at"] = stamp.isoformat()
    doc["speed_kmh"] = None
    doc["telemetry_updated_at"] = None
    rentals.save(doc)
    return _publish(enrich_rental(doc))


def update_rental(
    rental_id: str,
    *,
    ends_at: str | None = None,
    end: bool = False,
    ended_at: str | None = None,
) -> dict[str, Any]:
    if end:
        return end_rental(rental_id, ended_at)
    if ends_at:
        return extend_rental(rental_id, ends_at)
    raise APIError("Provide ends_at to extend the rental, or end=true to end it")


def rentals_summary(period: str | None = None) -> dict[str, Any]:
    rows = list_rentals(period=period)
    counted = [r for r in rows if r["status"] != "booked"]
    revenue = sum(r["company_share"] for r in counted)
    costs = sum(r["company_costs"] for r in counted)
    margin = sum(r["margin"] for r in counted)
    loss_making = [r for r in counted if r["margin"] < 0]
    running = [r for r in list_rentals() if r["status"] in {"running", "past_end"}]
    return {
        "period": period,
        "company_share_rate": company_share_rate(),
        "company_share_note": company_share_note(),
        "total_company_revenue": revenue,
        "total_costs": costs,
        "total_margin": margin,
        "loss_making_count": len(loss_making),
        "running_count": len(running),
        "rentals": rows,
        "demo_today": demo_today(),
    }


def map_rentals() -> list[dict[str, Any]]:
    return [r for r in list_rentals() if r.get("on_map")]


def tick_rentals() -> list[dict[str, Any]]:
    updated = []
    stamp = demo_now().isoformat()
    now = demo_now()
    for doc in rentals.list_all():
        status = _status(doc, now)
        if status not in {"running", "past_end"}:
            continue
        route = doc.get("route") or RENTAL_ROUTES.get(doc["rental_id"]) or _default_location()["route"]
        if not route:
            continue
        idx = int(doc.get("telemetry_index") or 0) % len(route)
        point = route[idx]
        doc["lat"] = point["lat"]
        doc["lng"] = point["lng"]
        doc["location"] = point["label"]
        doc["speed_kmh"] = point["speed_kmh"]
        doc["telemetry_updated_at"] = stamp
        doc["telemetry_index"] = (idx + 1) % len(route)
        rentals.save(doc)
        updated.append(
            {
                "rental_id": doc["rental_id"],
                "plate": doc["plate"],
                "lat": point["lat"],
                "lng": point["lng"],
                "location": point["label"],
                "speed_kmh": point["speed_kmh"],
                "telemetry_updated_at": stamp,
                "rented": True,
            }
        )
    return updated
