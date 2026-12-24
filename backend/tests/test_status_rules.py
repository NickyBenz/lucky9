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


def test_seed_split_and_overdue(client):
    stats = client.get("/api/v1/cars/stats").get_json()
    assert stats["total"] == 12
    assert stats["in_use"] == 5
    assert stats["idle"] == 4
    assert stats["detailing"] == 3
    assert set(stats["overdue_cleaning"]) == {"L9-009", "L9-010", "L9-012"}
    assert stats["overdue_service"] == ["L9-007"]


def test_detailing_cannot_go_directly_to_in_use(client):
    res = client.post("/api/v1/cars/L9-010/update-status", json={"status": "in_use", "driver_id": "DRV-06"})
    assert res.status_code == 400
    assert "idle" in res.get_json()["error"]["message"]


def test_work_order_complete_sets_idle(client):
    wo = client.get("/api/v1/work-orders/WO-010").get_json()["work_order"]
    for task in wo["tasks"]:
        tick = client.patch(f"/api/v1/work-orders/WO-010/tasks/{task['task_id']}", json={"completed": True})
        assert tick.status_code == 200
    blocked = client.post("/api/v1/work-orders/WO-010/complete")
    assert blocked.status_code == 400
    upload = client.post("/api/v1/photo-requests/PR-010/upload?sample=true")
    assert upload.status_code == 200
    done = client.post("/api/v1/work-orders/WO-010/complete")
    assert done.status_code == 200
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "idle"


def test_reset_is_idempotent(client):
    first = client.post("/api/v1/demo/reset")
    second = client.post("/api/v1/demo/reset")
    assert first.status_code == 200
    assert second.status_code == 200
    stats = client.get("/api/v1/cars/stats").get_json()
    assert stats["total"] == 12
    assert stats["detailing"] == 3
    assert verify_margin_math() == []


def test_mcp_tool_names_present():
    import ast
    import pathlib

    source = (pathlib.Path(__file__).resolve().parents[2] / "mcp" / "server.py").read_text()
    tree = ast.parse(source)
    names = {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and any(isinstance(dec, ast.Call) and getattr(dec.func, "attr", None) == "tool" for dec in node.decorator_list)
    }
    expected = {
        "list_cars",
        "get_car",
        "get_inventory_stats",
        "list_detailers",
        "list_work_orders",
        "list_photo_requests",
        "get_fleet_telemetry",
        "get_margins_summary",
        "get_car_financials",
        "update_car_status",
        "request_photo_evidence",
        "assign_detailer_work_order",
        "complete_work_order_task",
        "complete_work_order",
        "log_car_cost",
        "update_inventory_view",
        "list_rentals",
        "get_rental",
        "create_rental",
        "log_rental_entry",
        "update_rental",
    }
    assert expected.issubset(names)
