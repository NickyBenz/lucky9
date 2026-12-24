from __future__ import annotations

import threading
import time
from typing import Any

from flask import Flask

from app.extensions import serialize_doc
from app.repositories import cars
from app.repositories.base import collection
from app.services.clock import now_iso
from app.services.event_bus import event_bus
from app.services.rental_service import map_rentals, tick_rentals

_started = False
_lock = threading.Lock()


def _routes() -> dict[str, list[dict[str, Any]]]:
    docs = list(collection("telemetry_routes").find())
    return {d["car_id"]: d.get("points") or [] for d in docs}


def telemetry_snapshot() -> list[dict[str, Any]]:
    out = []
    for car in cars.list_all():
        item = {
            "car_id": car["car_id"],
            "plate": car["plate"],
            "status": car["status"],
            "location": car.get("location"),
            "lat": car.get("lat"),
            "lng": car.get("lng"),
            "speed_kmh": car.get("speed_kmh") if car["status"] == "in_use" else None,
            "location_live": car["status"] == "in_use",
            "location_note": None if car["status"] == "in_use" else "Last known — not live",
            "telemetry_updated_at": car.get("telemetry_updated_at"),
            "rented": False,
        }
        out.append(item)
    for rental in map_rentals():
        out.append(
            {
                "car_id": rental["rental_id"],
                "rental_id": rental["rental_id"],
                "plate": rental["plate"],
                "status": "in_use",
                "location": rental.get("location"),
                "lat": rental.get("lat"),
                "lng": rental.get("lng"),
                "speed_kmh": rental.get("speed_kmh"),
                "location_live": True,
                "location_note": None,
                "telemetry_updated_at": rental.get("telemetry_updated_at"),
                "rented": True,
                "driver_name": rental.get("driver_name"),
                "owner_name": rental.get("owner_name"),
            }
        )
    return out


def tick_once() -> list[dict[str, Any]]:
    routes = _routes()
    updated = []
    stamp = now_iso()
    for car in cars.list_all():
        if car["status"] != "in_use":
            continue
        points = routes.get(car["car_id"]) or []
        if not points:
            continue
        idx = int(car.get("telemetry_index") or 0) % len(points)
        point = points[idx]
        next_idx = (idx + 1) % len(points)
        cars.patch(
            car["car_id"],
            {
                "lat": point["lat"],
                "lng": point["lng"],
                "location": point["label"],
                "speed_kmh": point["speed_kmh"],
                "telemetry_updated_at": stamp,
                "telemetry_index": next_idx,
            },
        )
        updated.append(
            {
                "car_id": car["car_id"],
                "lat": point["lat"],
                "lng": point["lng"],
                "location": point["label"],
                "speed_kmh": point["speed_kmh"],
                "telemetry_updated_at": stamp,
            }
        )
    rented = tick_rentals()
    if updated or rented:
        event_bus.publish("telemetry.updated", {"cars": updated, "rentals": rented})
    return updated + rented


def start_telemetry_loop(app: Flask, interval: float = 4.0) -> None:
    global _started
    with _lock:
        if _started:
            return
        _started = True

    def run():
        while True:
            try:
                with app.app_context():
                    tick_once()
            except Exception as exc:  # noqa: BLE001
                app.logger.warning("Telemetry tick failed: %s", exc)
            time.sleep(interval)

    thread = threading.Thread(target=run, name="lucky9-telemetry", daemon=True)
    thread.start()
