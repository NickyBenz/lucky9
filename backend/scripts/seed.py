from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from flask import current_app, has_app_context

from app.constants import CLEANER_TASKS, REPAIRMAN_TASKS

DEMO_TODAY = "2026-12-22"

COLLECTIONS = [
    "cars",
    "detailers",
    "drivers",
    "work_orders",
    "photo_requests",
    "status_history",
    "costs",
    "financial_periods",
    "chat_sessions",
    "telemetry_routes",
    "rentals",
]

FLEET = [
    # car_id, plate, make, model, year, colour, odo, status, driver, detailer, wo, location, speed, cleaned, serviced, service_cost
    ("L9-001", "LX 1101", "Toyota", "Corolla", 2022, "White", 41200, "in_use", "DRV-01", None, None, "Central", 28, "2026-12-19", "2026-08-10", 4200),
    ("L9-002", "LX 1102", "Toyota", "Prius", 2021, "Silver", 53800, "in_use", "DRV-02", None, None, "Mong Kok", 15, "2026-12-18", "2026-07-22", 5100),
    ("L9-003", "LX 1103", "Honda", "Civic", 2023, "Black", 22100, "in_use", "DRV-03", None, None, "Tsim Sha Tsui", 32, "2026-12-20", "2026-09-01", 3800),
    ("L9-004", "LX 1104", "Toyota", "Camry", 2020, "White", 67100, "in_use", "DRV-04", None, None, "Causeway Bay (stopped)", 0, "2026-12-17", "2026-06-28", 6400),
    ("L9-005", "LX 1105", "Hyundai", "Ioniq", 2023, "Blue", 18400, "in_use", "DRV-05", None, None, "Kwun Tong", 21, "2026-12-19", "2026-10-02", 2900),
    ("L9-006", "LX 1106", "Toyota", "Corolla", 2021, "Grey", 45900, "idle", None, None, None, "Depot — Kowloon Bay", None, "2026-12-21", "2026-08-28", 4300),
    ("L9-007", "LX 1107", "Honda", "Accord", 2022, "Black", 33600, "idle", None, None, None, "Depot — Kowloon Bay", None, "2026-12-20", "2026-05-20", 5700),
    ("L9-008", "LX 1108", "Toyota", "Prius", 2023, "White", 15200, "idle", None, None, None, "Depot — Kowloon Bay", None, "2026-12-21", "2026-11-01", 2600),
    ("L9-009", "LX 1109", "Nissan", "Sentra", 2021, "Silver", 49800, "idle", None, None, None, "Depot — Kowloon Bay", None, "2026-12-13", "2026-06-30", 6100),
    ("L9-010", "LX 1110", "Toyota", "Corolla", 2020, "White", 62300, "detailing", None, "DET-01", "WO-010", "Detail bay 1", None, "2026-12-14", "2026-07-01", 5900),
    ("L9-011", "LX 1111", "Honda", "Civic", 2022, "Red", 30500, "pending", None, "DET-02", "WO-011", "Detail bay 2", None, "2026-12-15", "2026-08-18", 4400),
    ("L9-012", "LX 1112", "Toyota", "Camry", 2023, "Black", 19800, "detailing", None, "DET-01", "WO-012", "Detail bay 3", None, "2026-12-13", "2026-09-12", 3600),
]

COORDS = {
    "Central": (22.2819, 114.1582),
    "Mong Kok": (22.3193, 114.1694),
    "Tsim Sha Tsui": (22.2976, 114.1722),
    "Causeway Bay (stopped)": (22.2800, 114.1850),
    "Kwun Tong": (22.3104, 114.2260),
    "Depot — Kowloon Bay": (22.3236, 114.2135),
    "Detail bay 1": (22.3242, 114.2128),
    "Detail bay 2": (22.3240, 114.2132),
    "Detail bay 3": (22.3238, 114.2136),
    "Detail bay 4": (22.3244, 114.2124),
    "Detail bay 5": (22.3234, 114.2140),
    "Wan Chai": (22.2796, 114.1722),
    "Sha Tin": (22.3820, 114.1880),
    "Tuen Mun": (22.3910, 113.9770),
    "Tai Po": (22.4500, 114.1690),
    "Aberdeen": (22.2480, 114.1550),
    "Hung Hom": (22.3030, 114.1820),
    "Sham Shui Po": (22.3300, 114.1620),
    "Tsuen Wan": (22.3710, 114.1140),
    "North Point": (22.2910, 114.2000),
    "Yau Ma Tei": (22.3120, 114.1700),
    "Diamond Hill": (22.3400, 114.2020),
    "Tseung Kwan O": (22.3080, 114.2600),
    "Causeway Bay": (22.2800, 114.1850),
}

DETAILERS = [
    {"detailer_id": "DET-01", "display_name": "Mei Ling Chan", "shift": "Day", "role": "cleaner", "role_label": "Cleaner", "default_tasks": CLEANER_TASKS},
    {"detailer_id": "DET-02", "display_name": "Ho Yin Lau", "shift": "Day", "role": "repairman", "role_label": "Repairman", "default_tasks": REPAIRMAN_TASKS},
]

DRIVERS = [
    ("DRV-01", "Kenji Wong", True, "L9-001"),
    ("DRV-02", "Priya Shah", True, "L9-002"),
    ("DRV-03", "Marcus Ho", True, "L9-003"),
    ("DRV-04", "Elena Cruz", True, "L9-004"),
    ("DRV-05", "Samir Patel", True, "L9-005"),
    ("DRV-06", "Nina Lau", True, None),
    ("DRV-07", "Owen Cheung", True, None),
    ("DRV-08", "Farah Ali", True, None),
    ("DRV-09", "Leo Tam", True, None),
    ("DRV-10", "Grace Ng", False, None),
    ("DRV-11", "Hugo Yip", False, None),
    ("DRV-12", "Iris Fong", False, None),
    ("DRV-13", "Adrian Cheung", True, "L9-013"),
    ("DRV-14", "Bianca Ho", True, "L9-014"),
    ("DRV-15", "Calvin Yip", True, "L9-015"),
    ("DRV-16", "Diana Kwok", True, "L9-016"),
    ("DRV-17", "Ethan Lau", True, "L9-017"),
    ("DRV-18", "Fiona Mak", True, "L9-018"),
    ("DRV-19", "Gavin Tsang", True, "L9-019"),
    ("DRV-20", "Hannah Chow", True, "L9-020"),
    ("DRV-21", "Ivan Poon", True, "L9-021"),
    ("DRV-22", "Jasmine Hui", True, "L9-022"),
    ("DRV-23", "Keith Lam", True, "L9-023"),
    ("DRV-24", "Lydia So", True, "L9-024"),
    ("DRV-25", "Marco Sit", True, None),
    ("DRV-26", "Nadia Yeung", True, None),
]

EXTRA_MODELS = [
    ("Toyota", "Corolla"),
    ("Toyota", "Prius"),
    ("Honda", "Civic"),
    ("Toyota", "Camry"),
    ("Hyundai", "Ioniq"),
    ("Honda", "Accord"),
    ("Nissan", "Sentra"),
]
EXTRA_COLOURS = ["White", "Silver", "Black", "Grey", "Blue", "Red"]
EXTRA_ROAD = [
    "Wan Chai",
    "Sha Tin",
    "Tuen Mun",
    "Tai Po",
    "Aberdeen",
    "Hung Hom",
    "Sham Shui Po",
    "Tsuen Wan",
    "North Point",
    "Yau Ma Tei",
    "Diamond Hill",
    "Tseung Kwan O",
]


def _extra_fleet() -> list[tuple]:
    rows = []
    for index, number in enumerate(range(13, 37)):
        car_id = f"L9-{number:03d}"
        plate = f"LX {1100 + number}"
        make, model = EXTRA_MODELS[index % len(EXTRA_MODELS)]
        year = 2020 + (index % 4)
        colour = EXTRA_COLOURS[index % len(EXTRA_COLOURS)]
        odo = 16000 + index * 1700
        cleaned = "2026-12-20" if index % 5 else "2026-12-21"
        serviced = "2026-09-15" if index % 3 else "2026-10-08"
        service_cost = 2800 + (index % 6) * 400
        if number <= 24:
            location = EXTRA_ROAD[number - 13]
            rows.append((car_id, plate, make, model, year, colour, odo, "in_use", f"DRV-{number:02d}", None, None, location, 16 + (index % 18), cleaned, serviced, service_cost))
        elif number <= 31:
            rows.append((car_id, plate, make, model, year, colour, odo, "idle", None, None, None, "Depot — Kowloon Bay", None, cleaned, serviced, service_cost))
        elif number <= 34:
            bay = f"Detail bay {number - 30}"
            detailer = "DET-01" if number != 33 else "DET-02"
            rows.append((car_id, plate, make, model, year, colour, odo, "detailing", None, detailer, f"WO-{number:03d}", bay, None, cleaned, serviced, service_cost))
        else:
            bay = "Detail bay 5" if number == 36 else "Detail bay 4"
            detailer = "DET-02" if number == 35 else "DET-01"
            rows.append((car_id, plate, make, model, year, colour, odo, "pending", None, detailer, f"WO-{number:03d}", bay, None, cleaned, serviced, service_cost))
    return rows


FLEET = FLEET + _extra_fleet()

# November 2026 fixtures from the spec
NOV_FINANCIALS = [
    ("L9-001", 28000, 8400, 800, 0, 0, 1200, 400, 6000, 0.71),
    ("L9-002", 25500, 7650, 800, 0, 0, 1200, 400, 5250, 0.69),
    ("L9-003", 31000, 9300, 800, 0, 0, 1200, 350, 6950, 0.75),
    ("L9-004", 19800, 5940, 800, 6400, 200, 1400, 450, -3310, -0.56),
    ("L9-005", 27000, 8100, 800, 0, 0, 1100, 300, 5900, 0.73),
    ("L9-006", 12000, 3600, 800, 0, 900, 1200, 200, 500, 0.14),
    ("L9-007", 8000, 2400, 800, 5700, 1400, 1300, 250, -7050, -2.94),
    ("L9-008", 16000, 4800, 800, 0, 400, 1100, 200, 2300, 0.48),
    ("L9-009", 6000, 1800, 800, 0, 1600, 1200, 200, -2000, -1.11),
    ("L9-010", 4000, 1200, 800, 0, 1800, 1300, 200, -2900, -2.42),
    ("L9-011", 9000, 2700, 800, 0, 1100, 1200, 200, -600, -0.22),
    ("L9-012", 11000, 3300, 800, 0, 1000, 1200, 200, 100, 0.03),
]

# Historical months use the November mix scaled by a monthly factor.
HISTORY_FACTORS = {
    "2025-01": 0.78,
    "2025-02": 0.74,
    "2025-03": 0.86,
    "2025-04": 0.91,
    "2025-05": 0.88,
    "2025-06": 0.93,
    "2025-07": 0.97,
    "2025-08": 0.95,
    "2025-09": 0.90,
    "2025-10": 0.94,
    "2025-11": 0.99,
    "2025-12": 1.04,
    "2026-01": 0.80,
    "2026-02": 0.76,
    "2026-03": 0.87,
    "2026-04": 0.92,
    "2026-05": 0.89,
    "2026-06": 0.94,
    "2026-07": 0.98,
    "2026-08": 0.96,
    "2026-09": 0.91,
    "2026-10": 0.95,
}


def _scaled_financials(factor: float) -> list[tuple]:
    rows = []
    for car_id, gross, _share, cleaning, servicing, idle_m, insurance, other, _margin, _pct in november_financials():
        scaled_gross = round(gross * factor)
        scaled_cleaning = round(cleaning * factor)
        scaled_servicing = round(servicing * factor)
        scaled_idle = round(idle_m * factor)
        scaled_insurance = round(insurance * factor)
        scaled_other = round(other * factor)
        share = round(scaled_gross * 0.30)
        costs_total = scaled_cleaning + scaled_servicing + scaled_idle + scaled_insurance + scaled_other
        margin = share - costs_total
        margin_pct = round(margin / share, 2) if share else 0
        rows.append(
            (
                car_id,
                scaled_gross,
                share,
                scaled_cleaning,
                scaled_servicing,
                scaled_idle,
                scaled_insurance,
                scaled_other,
                margin,
                margin_pct,
            )
        )
    return rows


def _money_row(car_id: str, gross: int, cleaning: int, servicing: int, idle_m: int, insurance: int, other: int) -> tuple:
    share = round(gross * 0.30)
    costs_total = cleaning + servicing + idle_m + insurance + other
    margin = share - costs_total
    margin_pct = round(margin / share, 2) if share else 0
    return (car_id, gross, share, cleaning, servicing, idle_m, insurance, other, margin, margin_pct)


def extra_financials(period: str) -> list[tuple]:
    december = period == "2026-12"
    rows = []
    for index, car in enumerate(_extra_fleet()):
        car_id, _plate, _make, _model, _year, _colour, _odo, status, *_rest = car
        if status == "in_use":
            gross = 18000 + index * 400
            cleaning, servicing, idle_m, insurance, other = 800, 0, 0, 1200, 300
        elif status == "idle":
            gross = 7000 + index * 200
            cleaning, servicing, idle_m, insurance, other = 800, 0, 900, 1200, 200
        else:
            gross = 5000 + index * 150
            cleaning, servicing, idle_m, insurance, other = 800, 1800 if status == "detailing" else 0, 400, 1200, 200
        if december:
            gross = round(gross * 0.7)
            cleaning = round(cleaning * 0.75)
            servicing = round(servicing * 0.7)
            idle_m = round(idle_m * 0.7)
            insurance = round(insurance * 0.67)
            other = round(other * 0.7)
        rows.append(_money_row(car_id, gross, cleaning, servicing, idle_m, insurance, other))
    return rows


def november_financials() -> list[tuple]:
    return [*NOV_FINANCIALS, *extra_financials("2026-11")]


def december_financials() -> list[tuple]:
    return [*DEC_FINANCIALS, *extra_financials("2026-12")]


def history_financials() -> list[tuple[str, list[tuple]]]:
    return [(period, _scaled_financials(factor)) for period, factor in HISTORY_FACTORS.items()]


# December 2026 MTD — smaller illustrative numbers
DEC_FINANCIALS = [
    ("L9-001", 19600, 5880, 600, 0, 0, 800, 280, 4200, 0.71),
    ("L9-002", 17850, 5355, 600, 0, 0, 800, 280, 3675, 0.69),
    ("L9-003", 21700, 6510, 600, 0, 0, 800, 250, 4860, 0.75),
    ("L9-004", 13860, 4158, 600, 0, 150, 950, 320, 2138, 0.51),
    ("L9-005", 18900, 5670, 600, 0, 0, 750, 210, 4110, 0.72),
    ("L9-006", 8400, 2520, 600, 0, 650, 800, 140, 330, 0.13),
    ("L9-007", 5600, 1680, 600, 0, 980, 900, 180, -980, -0.58),
    ("L9-008", 11200, 3360, 600, 0, 280, 750, 140, 1590, 0.47),
    ("L9-009", 4200, 1260, 600, 0, 1120, 800, 140, -1400, -1.11),
    ("L9-010", 2800, 840, 600, 0, 1260, 900, 140, -2060, -2.45),
    ("L9-011", 6300, 1890, 600, 0, 770, 800, 140, -420, -0.22),
    ("L9-012", 7700, 2310, 600, 0, 700, 800, 140, 70, 0.03),
]


def _loop_route(lat: float, lng: float, label: str, speed: int, stopped: bool = False) -> list[dict[str, Any]]:
    if stopped:
        return [{"lat": lat, "lng": lng, "label": label, "speed_kmh": 0, "t_offset_sec": 0}]
    deltas = [
        (0.0000, 0.0000, speed),
        (0.0012, 0.0008, speed + 3),
        (0.0020, -0.0004, max(speed - 4, 8)),
        (0.0006, -0.0014, speed + 1),
        (-0.0008, -0.0006, max(speed - 2, 6)),
        (-0.0010, 0.0009, speed + 2),
    ]
    points = []
    for i, (dlat, dlng, spd) in enumerate(deltas):
        points.append(
            {
                "lat": round(lat + dlat, 6),
                "lng": round(lng + dlng, 6),
                "label": label,
                "speed_kmh": spd,
                "t_offset_sec": i * 4,
            }
        )
    return points


TELEMETRY_ROUTES = {
    "L9-001": _loop_route(22.2819, 114.1582, "Central", 28),
    "L9-002": _loop_route(22.3193, 114.1694, "Mong Kok", 15),
    "L9-003": _loop_route(22.2976, 114.1722, "Tsim Sha Tsui", 32),
    "L9-004": _loop_route(22.2800, 114.1850, "Causeway Bay (stopped)", 0, stopped=True),
    "L9-005": _loop_route(22.3104, 114.2260, "Kwun Tong", 21),
}
for row in FLEET:
    car_id, _plate, _make, _model, _year, _colour, _odo, status, _driver, _detailer, _wo, location, speed, *_rest = row
    if status == "in_use" and car_id not in TELEMETRY_ROUTES:
        lat, lng = COORDS[location]
        TELEMETRY_ROUTES[car_id] = _loop_route(lat, lng, location, speed or 18, stopped=speed == 0)


def _tasks(titles: list[str], done: bool = False) -> list[dict[str, Any]]:
    tasks = []
    for i, title in enumerate(titles, start=1):
        tasks.append(
            {
                "task_id": f"T{i}",
                "title": title,
                "status": "done" if done else "in_maintenance",
                "completed": done,
                "completed_at": "2026-12-22T09:10:00+08:00" if done else None,
            }
        )
    return tasks


def _financial_doc(period: str, row: tuple) -> dict[str, Any]:
    car_id, gross, share, cleaning, servicing, idle_m, insurance, other, margin, margin_pct = row
    costs_total = cleaning + servicing + idle_m + insurance + other
    return {
        "car_id": car_id,
        "period": period,
        "gross_trip_revenue": gross,
        "company_share": share,
        "company_share_rate": 0.30,
        "driver_revenue": gross,
        "cleaning": cleaning,
        "servicing": servicing,
        "idle_maintenance": idle_m,
        "insurance": insurance,
        "other_operating": other,
        "company_costs": costs_total,
        "margin": margin,
        "margin_pct": margin_pct,
    }


def _repos():
    from app.repositories import (
        cars,
        chat_sessions,
        costs,
        detailers,
        drivers,
        financial_periods,
        photo_requests,
        rentals,
        status_history,
        work_orders,
    )
    from app.repositories.base import collection

    return {
        "cars": cars,
        "chat_sessions": chat_sessions,
        "costs": costs,
        "detailers": detailers,
        "drivers": drivers,
        "financial_periods": financial_periods,
        "photo_requests": photo_requests,
        "rentals": rentals,
        "status_history": status_history,
        "work_orders": work_orders,
        "collection": collection,
    }


def ensure_indexes() -> None:
    repos = _repos()
    cars = repos["cars"]
    detailers = repos["detailers"]
    drivers = repos["drivers"]
    work_orders = repos["work_orders"]
    photo_requests = repos["photo_requests"]
    status_history = repos["status_history"]
    costs = repos["costs"]
    financial_periods = repos["financial_periods"]
    chat_sessions = repos["chat_sessions"]
    rentals = repos["rentals"]
    collection = repos["collection"]
    cars.ensure_indexes()
    detailers.ensure_indexes()
    drivers.ensure_indexes()
    work_orders.ensure_indexes()
    photo_requests.ensure_indexes()
    status_history.ensure_indexes()
    costs.ensure_indexes()
    financial_periods.ensure_indexes()
    chat_sessions.ensure_indexes()
    rentals.ensure_indexes()
    collection("telemetry_routes").create_index("car_id", unique=True)


def drop_demo_collections() -> None:
    from app.extensions import get_db

    db = get_db()
    for name in COLLECTIONS:
        db[name].drop()


def seed_all() -> None:
    from app.services.clock import add_days

    repos = _repos()
    cars = repos["cars"]
    detailers = repos["detailers"]
    drivers = repos["drivers"]
    work_orders = repos["work_orders"]
    photo_requests = repos["photo_requests"]
    status_history = repos["status_history"]
    costs = repos["costs"]
    financial_periods = repos["financial_periods"]
    collection = repos["collection"]

    ensure_indexes()
    today = DEMO_TODAY
    if has_app_context():
        today = current_app.config.get("DEMO_TODAY", DEMO_TODAY)

    for row in FLEET:
        (
            car_id, plate, make, model, year, colour, odo, status, driver, detailer, wo,
            location, speed, cleaned, serviced, service_cost,
        ) = row
        lat, lng = COORDS[location]
        cars.insert(
            {
                "car_id": car_id,
                "plate": plate,
                "make": make,
                "model": model,
                "year": year,
                "colour": colour,
                "odometer_km": odo,
                "status": status,
                "assigned_driver_id": driver,
                "detailer_id": detailer,
                "active_work_order_id": wo,
                "location": location,
                "lat": lat,
                "lng": lng,
                "speed_kmh": speed,
                "last_cleaned_at": cleaned,
                "last_serviced_at": serviced,
                "next_clean_due": add_days(cleaned, 7),
                "next_service_due": add_days(serviced, 180),
                "last_service_cost_hkd": service_cost,
                "telemetry_updated_at": f"{today}T15:00:00+08:00" if status == "in_use" else None,
                "telemetry_index": 0,
            }
        )

    for d in DETAILERS:
        detailers.insert(d)

    for driver_id, name, active, assigned in DRIVERS:
        drivers.insert(
            {
                "driver_id": driver_id,
                "display_name": name,
                "active": active,
                "assigned_car_id": assigned,
            }
        )

    work_orders.insert(
        {
            "work_order_id": "WO-010",
            "car_id": "L9-010",
            "detailer_id": "DET-01",
            "reason": "Clean",
            "status": "open",
            "tasks": _tasks(CLEANER_TASKS),
            "opened_at": "2026-12-22T08:00:00+08:00",
            "completed_at": None,
        }
    )
    work_orders.insert(
        {
            "work_order_id": "WO-011",
            "car_id": "L9-011",
            "detailer_id": "DET-02",
            "reason": "Repair",
            "status": "open",
            "tasks": _tasks(REPAIRMAN_TASKS, done=True),
            "opened_at": "2026-12-22T08:15:00+08:00",
            "completed_at": None,
        }
    )
    work_orders.insert(
        {
            "work_order_id": "WO-012",
            "car_id": "L9-012",
            "detailer_id": "DET-01",
            "reason": "Clean",
            "status": "open",
            "tasks": _tasks(CLEANER_TASKS),
            "opened_at": "2026-12-22T08:30:00+08:00",
            "completed_at": None,
        }
    )

    for row in FLEET:
        car_id, _plate, _make, _model, _year, _colour, _odo, status, _driver, detailer, wo, *_rest = row
        if status not in {"detailing", "pending"} or car_id in {"L9-010", "L9-011", "L9-012"}:
            continue
        tasks = REPAIRMAN_TASKS if detailer == "DET-02" else CLEANER_TASKS
        work_orders.insert(
            {
                "work_order_id": wo,
                "car_id": car_id,
                "detailer_id": detailer,
                "reason": "Repair" if detailer == "DET-02" else "Clean",
                "status": "open",
                "tasks": _tasks(tasks, done=status == "pending"),
                "opened_at": "2026-12-22T08:40:00+08:00",
                "completed_at": None,
            }
        )

    photo_requests.insert(
        {
            "request_id": "PR-011",
            "work_order_id": "WO-011",
            "task_id": "T1",
            "car_id": "L9-011",
            "requested_by": "admin",
            "prompt": "Fix the engine",
            "status": "pending",
            "image_ref": None,
            "sample_image": "dashboard-sample.jpg",
            "requested_at": "2026-12-22T08:20:00+08:00",
            "uploaded_at": None,
        }
    )

    seed_history = [
        ("L9-001", None, "in_use", "Assigned to driver", "admin_web", "2026-12-22T07:10:00+08:00"),
        ("L9-010", "idle", "detailing", "Sent to detailer", "admin_web", "2026-12-22T08:00:00+08:00"),
        ("L9-011", "idle", "detailing", "Sent to detailer", "admin_web", "2026-12-22T08:15:00+08:00"),
        ("L9-011", "detailing", "pending", "All servicing tasks completed", "detailer_ios", "2026-12-22T09:10:00+08:00"),
        ("L9-012", "idle", "detailing", "Sent to detailer", "admin_web", "2026-12-22T08:30:00+08:00"),
    ]
    for car_id, frm, to, trigger, source, at in seed_history:
        status_history.insert(
            {
                "car_id": car_id,
                "from_status": frm,
                "to_status": to,
                "trigger": trigger,
                "source": source,
                "at": at,
            }
        )

    for period, rows in history_financials():
        for row in rows:
            financial_periods.insert(_financial_doc(period, row))

    for row in november_financials():
        financial_periods.insert(_financial_doc("2026-11", row))
        car_id, gross, share, cleaning, servicing, idle_m, insurance, other, margin, margin_pct = row
        if servicing:
            costs.insert(
                {
                    "cost_id": f"COST-NOV-{car_id}-SERV",
                    "car_id": car_id,
                    "category": "servicing",
                    "amount_hkd": servicing,
                    "date": "2026-11-15",
                    "note": "November servicing",
                    "source": "seed",
                    "period": "2026-11",
                }
            )
        if idle_m:
            costs.insert(
                {
                    "cost_id": f"COST-NOV-{car_id}-IDLE",
                    "car_id": car_id,
                    "category": "idle_maintenance",
                    "amount_hkd": idle_m,
                    "date": "2026-11-20",
                    "note": "November idle maintenance",
                    "source": "seed",
                    "period": "2026-11",
                }
            )
        costs.insert(
            {
                "cost_id": f"COST-NOV-{car_id}-CLEAN",
                "car_id": car_id,
                "category": "cleaning",
                "amount_hkd": cleaning,
                "date": "2026-11-28",
                "note": "November cleaning",
                "source": "seed",
                "period": "2026-11",
            }
        )

    for row in december_financials():
        financial_periods.insert(_financial_doc("2026-12", row))

    for car_id, points in TELEMETRY_ROUTES.items():
        collection("telemetry_routes").insert_one({"car_id": car_id, "points": points})

    seed_rentals()

    if has_app_context():
        storage = current_app.extensions.get("photo_storage")
        if storage:
            storage.reset()


def _entry(entry_id: str, kind: str, amount: int, date: str, note: str) -> dict[str, Any]:
    return {
        "entry_id": entry_id,
        "kind": kind,
        "amount_hkd": amount,
        "date": date,
        "note": note,
        "logged_at": f"{date}T18:00:00+08:00",
        "source": "seed",
    }


RENTALS = [
    {
        "rental_id": "RENT-001",
        "owner_name": "Chan Wai Keung",
        "owner_phone": "9123 4401",
        "plate": "RX 2201",
        "make": "Toyota",
        "model": "Prius",
        "year": 2021,
        "colour": "White",
        "driver_name": "Jason Lam",
        "driver_phone": "6112 8801",
        "starts_at": "2026-12-18T08:00:00+08:00",
        "ends_at": "2026-12-25T20:00:00+08:00",
        "ended_at": None,
        "rent_hkd": 4200,
        "location": "Wan Chai",
        "lat": 22.2783,
        "lng": 114.1747,
        "speed_kmh": 22,
        "telemetry_index": 0,
        "entries": [
            _entry("RE-001", "revenue", 9800, "2026-12-19", "Driver revenue after Uber's cut"),
            _entry("RE-002", "revenue", 8700, "2026-12-21", "Driver revenue after Uber's cut"),
            _entry("RE-003", "fuel", 620, "2026-12-20", "Fuel"),
            _entry("RE-004", "tolls", 180, "2026-12-21", "Harbour tunnels"),
        ],
    },
    {
        "rental_id": "RENT-002",
        "owner_name": "Mei Ling Ho",
        "owner_phone": "9234 5512",
        "plate": "RX 2202",
        "make": "Honda",
        "model": "Civic",
        "year": 2022,
        "colour": "Black",
        "driver_name": "Tony Cheung",
        "driver_phone": "6223 9902",
        "starts_at": "2026-12-20T07:00:00+08:00",
        "ends_at": "2026-12-27T19:00:00+08:00",
        "ended_at": None,
        "rent_hkd": 5600,
        "location": "Sha Tin",
        "lat": 22.3820,
        "lng": 114.1880,
        "speed_kmh": 34,
        "telemetry_index": 0,
        "entries": [
            _entry("RE-001", "revenue", 9200, "2026-12-21", "Driver revenue after Uber's cut"),
            _entry("RE-002", "fuel", 410, "2026-12-21", "Fuel"),
            _entry("RE-003", "tolls", 95, "2026-12-21", "Lion Rock Tunnel"),
        ],
    },
    {
        "rental_id": "RENT-003",
        "owner_name": "Peter Yip",
        "owner_phone": "9345 6623",
        "plate": "RX 2203",
        "make": "Toyota",
        "model": "Camry",
        "year": 2020,
        "colour": "Silver",
        "driver_name": "Ahmed Khan",
        "driver_phone": "6334 1103",
        "starts_at": "2026-11-01T08:00:00+08:00",
        "ends_at": "2026-11-14T20:00:00+08:00",
        "ended_at": "2026-11-14T20:00:00+08:00",
        "rent_hkd": 8400,
        "location": "Kwun Tong",
        "lat": 22.3104,
        "lng": 114.2260,
        "speed_kmh": None,
        "telemetry_index": 0,
        "entries": [
            _entry("RE-001", "revenue", 22000, "2026-11-07", "Driver revenue after Uber's cut"),
            _entry("RE-002", "revenue", 20000, "2026-11-14", "Driver revenue after Uber's cut"),
            _entry("RE-003", "fuel", 1100, "2026-11-10", "Fuel"),
            _entry("RE-004", "tolls", 340, "2026-11-12", "Tolls"),
        ],
    },
    {
        "rental_id": "RENT-004",
        "owner_name": "Susan Ng",
        "owner_phone": "9456 7734",
        "plate": "RX 2204",
        "make": "Hyundai",
        "model": "Ioniq",
        "year": 2023,
        "colour": "Blue",
        "driver_name": "Carmen Lee",
        "driver_phone": "6445 2204",
        "starts_at": "2026-12-08T08:00:00+08:00",
        "ends_at": "2026-12-18T20:00:00+08:00",
        "ended_at": "2026-12-18T20:00:00+08:00",
        "rent_hkd": 7200,
        "location": "Tsim Sha Tsui",
        "lat": 22.2976,
        "lng": 114.1722,
        "speed_kmh": None,
        "telemetry_index": 0,
        "entries": [
            _entry("RE-001", "revenue", 11000, "2026-12-14", "Driver revenue after Uber's cut"),
            _entry("RE-002", "fuel", 780, "2026-12-12", "Fuel"),
            _entry("RE-003", "tolls", 210, "2026-12-16", "Tolls"),
        ],
    },
    {
        "rental_id": "RENT-005",
        "owner_name": "David Chow",
        "owner_phone": "9567 8845",
        "plate": "RX 2205",
        "make": "Toyota",
        "model": "Corolla",
        "year": 2022,
        "colour": "Grey",
        "driver_name": "Ryan Tam",
        "driver_phone": "6556 3305",
        "starts_at": "2026-12-24T08:00:00+08:00",
        "ends_at": "2026-12-31T20:00:00+08:00",
        "ended_at": None,
        "rent_hkd": 5600,
        "location": "Hong Kong",
        "lat": 22.3193,
        "lng": 114.1694,
        "speed_kmh": None,
        "telemetry_index": 0,
        "entries": [],
    },
]


def seed_rentals() -> None:
    from app.repositories import rentals
    from app.services.rental_service import RENTAL_ROUTES, _default_location

    for row in RENTALS:
        doc = dict(row)
        doc["route"] = RENTAL_ROUTES.get(doc["rental_id"]) or _default_location()["route"]
        doc["telemetry_updated_at"] = "2026-12-22T15:00:00+08:00" if not doc.get("ended_at") and doc["rental_id"] in {"RENT-001", "RENT-002"} else None
        doc["created_at"] = doc["starts_at"]
        doc["created_by"] = "seed"
        rentals.insert(doc)


def seed_if_empty() -> bool:
    repos = _repos()
    ensure_indexes()
    seeded = False
    if not repos["cars"].list_all():
        seed_all()
        return True
    if not repos["rentals"].list_all():
        seed_rentals()
        seeded = True
    roster = repos["detailers"].list_all()
    if any(not item.get("role") or item.get("display_name") in {"Cleaner", "Repairman", "Maya Tan", "Chris Vega", "Riley Park"} for item in roster):
        reset_demo()
        return True
    cars = repos["cars"].list_all()
    if not any(car.get("status") == "pending" for car in cars):
        reset_demo()
        return True
    periods = {row.get("period") for row in repos["financial_periods"].list_all()}
    if "2025-01" not in periods:
        reset_demo()
        return True
    if len(cars) < 30:
        reset_demo()
        return True
    return seeded


def reset_demo() -> None:
    drop_demo_collections()
    seed_all()


def verify_margin_math() -> list[str]:
    errors = []
    checks = [("2026-11", november_financials()), ("2026-12", december_financials()), *history_financials()]
    for period, rows in checks:
        for row in rows:
            car_id, gross, share, cleaning, servicing, idle_m, insurance, other, margin, margin_pct = row
            expected_share = round(gross * 0.30)
            if share != expected_share:
                errors.append(f"{period} {car_id} share {share} != {expected_share}")
            costs_total = cleaning + servicing + idle_m + insurance + other
            expected_margin = share - costs_total
            if margin != expected_margin:
                errors.append(f"{period} {car_id} margin {margin} != {expected_margin}")
    return errors


if __name__ == "__main__":
    from app import create_app

    app = create_app()
    with app.app_context():
        reset_demo()
        print("Seeded Lucky9 demo database")
        issues = verify_margin_math()
        if issues:
            raise SystemExit("Margin math errors: " + "; ".join(issues))
        print("Margin math verified")
