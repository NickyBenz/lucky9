from __future__ import annotations

from typing import Any

from app.auth.middleware import actor_source
from app.errors import APIError, NotFoundError
from app.repositories import cars, costs, financial_periods
from app.services.catalog import get_enriched_car, list_enriched_cars
from app.services.clock import demo_today, now_iso
from app.services.event_bus import event_bus
from app.repositories.financial_periods import list_all as list_financial_rows
from app.services.periods import period_catalog, resolve_period
from app.services.rental_service import company_share_note, company_share_rate, rentals_summary

COST_FIELD = {
    "servicing": "servicing",
    "cleaning": "cleaning",
    "repair": "other_operating",
    "idle_maintenance": "idle_maintenance",
    "insurance": "insurance",
    "other_operating": "other_operating",
}

DEFAULT_PERIOD = "2026-11"
SUM_FIELDS = (
    "gross_trip_revenue",
    "company_share",
    "cleaning",
    "servicing",
    "idle_maintenance",
    "insurance",
    "other_operating",
)


def available_months() -> list[str]:
    return sorted({row["period"] for row in list_financial_rows()})


def resolved_period(period: str | None) -> dict:
    return resolve_period(period or DEFAULT_PERIOD, available_months(), demo_today())


def _period_card(
    period_id: str,
    months: list[str],
    label: str,
    rows_by_month: dict[str, list[dict[str, Any]]],
    rentals: list[dict[str, Any]],
) -> dict[str, Any]:
    own_rows = [row for month in months for row in rows_by_month.get(month, [])]
    own_margin = sum(row["margin"] for row in own_rows)
    own_revenue = sum(row["company_share"] for row in own_rows)
    own_by_car: dict[str, int] = {}
    for row in own_rows:
        own_by_car[row["car_id"]] = own_by_car.get(row["car_id"], 0) + row["margin"]
    month_set = set(months)
    rented_rows = [
        rental
        for rental in rentals
        if rental["status"] != "booked" and (rental.get("starts_at") or "")[:7] in month_set
    ]
    rented_margin = sum(rental["margin"] for rental in rented_rows)
    rented_revenue = sum(rental["company_share"] for rental in rented_rows)
    loss_making = sum(1 for margin in own_by_car.values() if margin < 0) + sum(1 for rental in rented_rows if rental["margin"] < 0)
    return {
        "id": period_id,
        "label": label,
        "own_margin": own_margin,
        "rented_margin": rented_margin,
        "combined_margin": own_margin + rented_margin,
        "own_revenue": own_revenue,
        "combined_revenue": own_revenue + rented_revenue,
        "loss_making_count": loss_making,
    }


def list_periods() -> dict:
    from app.services.rental_service import list_rentals

    months = available_months()
    today = demo_today()
    catalog = period_catalog(months, today)
    rows_by_month: dict[str, list[dict[str, Any]]] = {}
    for row in list_financial_rows():
        rows_by_month.setdefault(row["period"], []).append(row)
    rentals = list_rentals()

    def card(period_id: str) -> dict[str, Any]:
        resolved = resolve_period(period_id, months, today)
        return _period_card(resolved["id"], resolved["months"], resolved["label"], rows_by_month, rentals)

    catalog["to_date"] = [card("mtd"), card("ytd")]
    catalog["month_totals"] = [card(item["id"]) for item in catalog["months"]]
    catalog["year_totals"] = [card(item["id"]) for item in catalog["years"]]
    return catalog


def _recompute(doc: dict[str, Any]) -> dict[str, Any]:
    rate = company_share_rate()
    doc["company_share"] = round(doc["gross_trip_revenue"] * rate)
    doc["company_share_rate"] = rate
    doc["driver_revenue"] = doc["gross_trip_revenue"]
    doc["company_costs"] = (
        doc.get("cleaning", 0)
        + doc.get("servicing", 0)
        + doc.get("idle_maintenance", 0)
        + doc.get("insurance", 0)
        + doc.get("other_operating", 0)
    )
    doc["margin"] = doc["company_share"] - doc["company_costs"]
    doc["margin_pct"] = round(doc["margin"] / doc["company_share"], 4) if doc["company_share"] else None
    return doc


def _car_lookup() -> dict[str, dict[str, Any]]:
    return {car["car_id"]: car for car in list_enriched_cars()}


def _attach_car(doc: dict[str, Any], cars_by_id: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    car = (cars_by_id or _car_lookup()).get(doc["car_id"]) or {}
    out = dict(doc)
    out["plate"] = car.get("plate")
    out["make"] = car.get("make")
    out["model"] = car.get("model")
    out["status"] = car.get("status")
    out["status_label"] = car.get("status_label")
    out["last_service_cost_hkd"] = car.get("last_service_cost_hkd")
    out["next_service_due"] = car.get("next_service_due")
    out["last_serviced_at"] = car.get("last_serviced_at")
    out["service_overdue"] = car.get("service_overdue")
    out["driver_revenue"] = out.get("gross_trip_revenue")
    return out


def _aggregate_month_rows(months: list[str]) -> list[dict[str, Any]]:
    totals: dict[str, dict[str, Any]] = {}
    for month in months:
        for row in financial_periods.list_period(month):
            current = totals.get(row["car_id"])
            if not current:
                current = {"car_id": row["car_id"], "period": month, **{field: 0 for field in SUM_FIELDS}}
                totals[row["car_id"]] = current
            for field in SUM_FIELDS:
                current[field] = (current.get(field) or 0) + (row.get(field) or 0)
    rows = []
    for car_id in sorted(totals):
        row = totals[car_id]
        row["driver_revenue"] = row["gross_trip_revenue"]
        row["company_costs"] = (
            row["cleaning"] + row["servicing"] + row["idle_maintenance"] + row["insurance"] + row["other_operating"]
        )
        row["margin"] = row["company_share"] - row["company_costs"]
        row["margin_pct"] = round(row["margin"] / row["company_share"], 4) if row["company_share"] else None
        rows.append(row)
    return rows


def period_rows(period: str) -> list[dict[str, Any]]:
    resolved = resolved_period(period)
    if not resolved["months"]:
        raise APIError(f"No financials for {resolved['label']}")
    cars_by_id = _car_lookup()
    return [_attach_car(row, cars_by_id) for row in _aggregate_month_rows(resolved["months"])]


def margins_summary(period: str = DEFAULT_PERIOD) -> dict[str, Any]:
    rows = period_rows(period)
    total_revenue = sum(r["company_share"] for r in rows)
    total_costs = sum(r["company_costs"] for r in rows)
    total_margin = sum(r["margin"] for r in rows)
    loss_making = [r for r in rows if r["margin"] < 0]
    fleet = list_enriched_cars()
    idle_ids = {c["car_id"] for c in fleet if c["status"] == "idle"}
    in_use_ids = {c["car_id"] for c in fleet if c["status"] == "in_use"}
    idle_rows = [r for r in rows if r["car_id"] in idle_ids]
    in_use_rows = [r for r in rows if r["car_id"] in in_use_ids]
    resolved = resolved_period(period)
    rented = rentals_summary(period)
    combined_revenue = total_revenue + rented["total_company_revenue"]
    combined_costs = total_costs + rented["total_costs"]
    combined_margin = total_margin + rented["total_margin"]
    return {
        "period": resolved["id"],
        "period_label": resolved["label"],
        "period_kind": resolved["kind"],
        "months": resolved["months"],
        "company_share_rate": company_share_rate(),
        "company_share_note": company_share_note(),
        "total_company_revenue": total_revenue,
        "total_costs": total_costs,
        "total_margin": total_margin,
        "loss_making_count": len(loss_making),
        "own_fleet": {
            "total_company_revenue": total_revenue,
            "total_costs": total_costs,
            "total_margin": total_margin,
            "loss_making_count": len(loss_making),
        },
        "rented": {
            "total_company_revenue": rented["total_company_revenue"],
            "total_costs": rented["total_costs"],
            "total_margin": rented["total_margin"],
            "loss_making_count": rented["loss_making_count"],
            "running_count": rented["running_count"],
            "rentals": rented["rentals"],
        },
        "combined": {
            "total_company_revenue": combined_revenue,
            "total_costs": combined_costs,
            "total_margin": combined_margin,
            "loss_making_count": len(loss_making) + rented["loss_making_count"],
        },
        "loss_making_cars": [
            {"car_id": r["car_id"], "plate": r["plate"], "margin": r["margin"], "margin_pct": r["margin_pct"]}
            for r in loss_making
        ],
        "cars": rows,
        "in_use_comparison": in_use_rows,
        "idle_maintenance": [
            {
                "car_id": r["car_id"],
                "plate": r["plate"],
                "idle_maintenance": r["idle_maintenance"],
                "company_share": r["company_share"],
                "margin": r["margin"],
                "status": r["status"],
            }
            for r in idle_rows
        ],
        "idle_maintenance_total": sum(r["idle_maintenance"] for r in idle_rows),
        "servicing": [
            {
                "car_id": r["car_id"],
                "plate": r["plate"],
                "servicing": r["servicing"],
                "last_service_cost_hkd": r["last_service_cost_hkd"],
                "next_service_due": r["next_service_due"],
                "last_serviced_at": r["last_serviced_at"],
                "service_overdue": r["service_overdue"],
            }
            for r in rows
        ],
        "demo_today": demo_today(),
    }


def car_financials(car_id: str, period: str = DEFAULT_PERIOD) -> dict[str, Any]:
    car = cars.get(car_id)
    if not car:
        raise NotFoundError(f"Car {car_id} was not found")
    resolved = resolved_period(period)
    rows = [row for row in _aggregate_month_rows(resolved["months"]) if row["car_id"] == car["car_id"]]
    if not rows:
        raise NotFoundError(f"No financials for {car_id} in {resolved['label']}")
    attached = _attach_car(rows[0], _car_lookup())
    attached["period"] = resolved["id"]
    attached["period_label"] = resolved["label"]
    attached["cost_log"] = [
        item for item in costs.list_all({"car_id": car["car_id"]}) if item.get("period") in resolved["months"]
    ]
    attached["company_share_note"] = company_share_note()
    return attached


def log_cost(
    car_id: str,
    category: str,
    amount_hkd: float,
    date: str | None = None,
    note: str | None = None,
    period: str | None = None,
) -> dict[str, Any]:
    car = cars.get(car_id)
    if not car:
        raise NotFoundError(f"Car {car_id} was not found")
    if amount_hkd <= 0:
        raise APIError("amount_hkd must be greater than 0")
    if category not in COST_FIELD:
        raise APIError(f"Invalid cost category {category}")
    date = date or demo_today()
    period = period or date[:7]
    if period in {"mtd", "ytd"} or (len(period) == 4 and period.isdigit()):
        period = date[:7]
    if period not in available_months():
        raise APIError(f"Unknown period {period}")
    record = {
        "cost_id": costs.next_id(),
        "car_id": car_id,
        "category": category,
        "amount_hkd": amount_hkd,
        "date": date,
        "note": note,
        "source": actor_source(),
        "period": period,
        "logged_at": now_iso(),
    }
    costs.insert(record)
    row = financial_periods.get(car_id, period)
    if not row:
        raise NotFoundError(f"No financials for {car_id} in {period}")
    field = COST_FIELD[category]
    row[field] = (row.get(field) or 0) + amount_hkd
    financial_periods.save(_recompute(row))
    if category == "servicing":
        cars.patch(car_id, {"last_service_cost_hkd": amount_hkd, "last_serviced_at": date})
    updated = car_financials(car_id, period)
    event_bus.publish("cost.logged", {"cost": record, "financials": updated})
    event_bus.publish("car.updated", {"car": get_enriched_car(car_id)})
    return {"ok": True, "cost": record, "financials": updated}
