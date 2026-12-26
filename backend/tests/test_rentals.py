import os

import pytest

from app.config import TestConfig
from app.extensions import get_db
from scripts.seed import reset_demo, verify_margin_math


@pytest.fixture()
def client():
    os.environ.setdefault("TEST_MONGO_URI", os.getenv("MONGO_URI", "mongodb://localhost:27017/lucky9_test"))
    from app import create_app

    app = create_app(TestConfig)
    app.config["TESTING"] = True
    with app.app_context():
        try:
            get_db().command("ping")
        except Exception as exc:  # noqa: BLE001
            pytest.skip(f"MongoDB unavailable: {exc}")
        reset_demo()
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        get_db().client.drop_database(get_db().name)


def test_own_fleet_figures_unchanged(client):
    stats = client.get("/api/v1/cars/stats").get_json()
    assert stats["total"] == 36
    assert stats["in_use"] == 17
    summary = client.get("/api/v1/financials?period=2026-11").get_json()
    original = [row for row in summary["cars"] if row["car_id"] <= "L9-012"]
    assert sum(row["company_share"] for row in original) == 59190
    assert sum(row["company_costs"] for row in original) == 48050
    assert sum(row["margin"] for row in original) == 11140
    assert sum(1 for row in original if row["margin"] < 0) == 5
    assert len(summary["cars"]) == 36
    assert verify_margin_math() == []
    assert "after Uber's cut" in summary["company_share_note"]


def test_seeded_rental_share_and_margin(client):
    rental = client.get("/api/v1/rentals/RENT-001").get_json()["rental"]
    assert rental["status"] == "running"
    assert rental["driver_revenue"] == 18500
    assert rental["company_share"] == 5550
    assert rental["fuel"] == 620
    assert rental["tolls"] == 180
    assert rental["company_costs"] == 5000
    assert rental["margin"] == 550

    loss = client.get("/api/v1/rentals/RENT-002").get_json()["rental"]
    assert loss["status"] == "running"
    assert loss["margin"] == -3345

    ended_loss = client.get("/api/v1/rentals/RENT-004").get_json()["rental"]
    assert ended_loss["status"] == "ended"
    assert ended_loss["margin"] == -4890

    booked = client.get("/api/v1/rentals/RENT-005").get_json()["rental"]
    assert booked["status"] == "booked"


def test_rental_period_totals_and_combined_margin(client):
    november = client.get("/api/v1/financials?period=2026-11").get_json()
    assert november["rented"]["total_margin"] == 2760
    original_margin = sum(row["margin"] for row in november["cars"] if row["car_id"] <= "L9-012")
    assert original_margin == 11140
    assert november["combined"]["total_margin"] == november["own_fleet"]["total_margin"] + 2760

    december = client.get("/api/v1/financials?period=2026-12").get_json()
    rented_ids = {row["rental_id"] for row in december["rented"]["rentals"]}
    assert rented_ids == {"RENT-001", "RENT-002", "RENT-004", "RENT-005"}
    assert december["rented"]["total_margin"] == 550 - 3345 - 4890
    assert december["own_fleet"]["total_margin"] == december["total_margin"]


def test_overlap_and_detailer_block(client):
    overlap = client.post(
        "/api/v1/rentals",
        json={
            "owner_name": "New Owner",
            "plate": "RX 2201",
            "driver_name": "New Driver",
            "starts_at": "2026-12-21T08:00:00+08:00",
            "ends_at": "2026-12-23T20:00:00+08:00",
            "rent_hkd": 2000,
        },
    )
    assert overlap.status_code == 409

    blocked = client.post("/api/v1/cars/RENT-001/send-to-detailer", json={"detailer_id": "DET-01"})
    assert blocked.status_code == 400
    assert "rented car" in blocked.get_json()["error"]["message"]

    blocked_plate = client.post("/api/v1/cars/RX 2201/update-status", json={"status": "detailing", "detailer_id": "DET-01"})
    assert blocked_plate.status_code == 400
    assert "rented car" in blocked_plate.get_json()["error"]["message"]


def test_only_running_rentals_on_map(client):
    snap = client.get("/api/v1/telemetry").get_json()["cars"]
    rented = [row for row in snap if row.get("rented")]
    ids = {row["rental_id"] for row in rented}
    assert ids == {"RENT-001", "RENT-002"}
    own = [row for row in snap if not row.get("rented")]
    assert len(own) == 36


def test_log_entry_extend_end_and_delete(client):
    created = client.post(
        "/api/v1/rentals",
        json={
            "owner_name": "Live Owner",
            "plate": "RX 2299",
            "driver_name": "Live Driver",
            "starts_at": "2026-12-22T08:00:00+08:00",
            "ends_at": "2026-12-23T20:00:00+08:00",
            "rent_hkd": 1500,
            "make": "Toyota",
            "model": "Prius",
        },
    )
    assert created.status_code == 200
    rental_id = created.get_json()["rental"]["rental_id"]

    logged = client.post(
        f"/api/v1/rentals/{rental_id}/entries",
        json={"kind": "revenue", "amount_hkd": 4000, "note": "Shift"},
    )
    assert logged.status_code == 200
    fuel = client.post(f"/api/v1/rentals/{rental_id}/entries", json={"kind": "fuel", "amount_hkd": 200})
    tolls = client.post(f"/api/v1/rentals/{rental_id}/entries", json={"kind": "tolls", "amount_hkd": 50})
    assert fuel.status_code == 200 and tolls.status_code == 200
    rental = client.get(f"/api/v1/rentals/{rental_id}").get_json()["rental"]
    assert rental["company_share"] == 1200
    assert rental["margin"] == 1200 - 1500 - 200 - 50

    entry_id = rental["entries"][-1]["entry_id"]
    deleted = client.delete(f"/api/v1/rentals/{rental_id}/entries/{entry_id}")
    assert deleted.status_code == 200
    after_delete = deleted.get_json()["rental"]
    assert after_delete["tolls"] == 0

    extended = client.post(
        f"/api/v1/rentals/{rental_id}/update",
        json={"ends_at": "2026-12-26T20:00:00+08:00"},
    )
    assert extended.status_code == 200
    ended = client.post(f"/api/v1/rentals/{rental_id}/update", json={"end": True})
    assert ended.status_code == 200
    assert ended.get_json()["rental"]["status"] == "ended"
