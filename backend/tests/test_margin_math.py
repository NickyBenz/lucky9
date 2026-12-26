import os

import pytest

from app.config import TestConfig
from app.extensions import get_db
from scripts.seed import DEC_FINANCIALS, NOV_FINANCIALS, reset_demo, verify_margin_math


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


def test_november_and_december_margin_math():
    assert verify_margin_math() == []


def test_november_l9_004_and_l9_007_match_spec():
    rows = {row[0]: row for row in NOV_FINANCIALS}
    assert rows["L9-004"][8] == -3310
    assert rows["L9-007"][8] == -7050
    assert rows["L9-003"][8] == 6950


def test_december_period_has_the_full_fleet():
    from scripts.seed import FLEET, december_financials, november_financials

    assert len(FLEET) == 36
    assert len(DEC_FINANCIALS) == 12
    assert len(NOV_FINANCIALS) == 12
    assert len(november_financials()) == 36
    assert len(december_financials()) == 36


def test_mtd_ytd_month_and_year_margins(client):
    periods = client.get("/api/v1/financials/periods").get_json()
    assert periods["mtd"]["id"] == "mtd"
    assert periods["ytd"]["id"] == "ytd"
    assert {row["id"] for row in periods["months"]} >= {"2026-12", "2026-11", "2026-01", "2025-12", "2025-01"}
    assert {row["id"] for row in periods["years"]} == {"2026", "2025"}

    november = client.get("/api/v1/financials?period=2026-11").get_json()
    december = client.get("/api/v1/financials?period=2026-12").get_json()
    mtd = client.get("/api/v1/financials?period=mtd").get_json()
    ytd = client.get("/api/v1/financials?period=ytd").get_json()
    year_2026 = client.get("/api/v1/financials?period=2026").get_json()
    year_2025 = client.get("/api/v1/financials?period=2025").get_json()
    january = client.get("/api/v1/financials?period=2026-01").get_json()

    assert mtd["own_fleet"]["total_margin"] == december["own_fleet"]["total_margin"]
    assert mtd["period_label"] == "December 2026 MTD"
    assert ytd["own_fleet"]["total_margin"] == year_2026["own_fleet"]["total_margin"]
    assert ytd["own_fleet"]["total_margin"] != november["own_fleet"]["total_margin"]
    assert january["cars"]
    assert year_2025["cars"]
    assert year_2025["own_fleet"]["total_margin"] != year_2026["own_fleet"]["total_margin"]
    assert len(ytd["months"]) == 12

    car_ytd = client.get("/api/v1/financials/L9-001?period=ytd").get_json()
    car_nov = client.get("/api/v1/financials/L9-001?period=2026-11").get_json()
    car_dec = client.get("/api/v1/financials/L9-001?period=2026-12").get_json()
    assert car_ytd["gross_trip_revenue"] > car_nov["gross_trip_revenue"] + car_dec["gross_trip_revenue"]
