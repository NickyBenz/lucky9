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
    assert stats["detailing"] == 2
    assert stats["pending"] == 1
    assert set(stats["overdue_cleaning"]) == {"L9-009", "L9-010", "L9-012"}
    assert stats["overdue_service"] == ["L9-007"]


def test_detailing_cannot_go_directly_to_in_use(client):
    res = client.post("/api/v1/cars/L9-010/update-status", json={"status": "in_use", "driver_id": "DRV-06"})
    assert res.status_code == 400
    assert "idle" in res.get_json()["error"]["message"]


def test_pending_review_photo_reject_and_sign_off(client):
    roster = client.get("/api/v1/detailers").get_json()["detailers"]
    assert {(item["display_name"], item["role_label"]) for item in roster} == {("Mei Ling Chan", "Cleaner"), ("Ho Yin Lau", "Repairman")}

    early_photo = client.post("/api/v1/work-orders/WO-010/photo-requests", json={"task_id": "T1", "prompt": "Wipe the windows"})
    assert early_photo.status_code == 400

    tick = client.patch("/api/v1/work-orders/WO-010/tasks/T1", json={"completed": True})
    assert tick.status_code == 200
    task = next(item for item in tick.get_json()["work_order"]["tasks"] if item["task_id"] == "T1")
    assert task["status"] == "done"
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "detailing"

    client.patch("/api/v1/work-orders/WO-010/tasks/T2", json={"completed": True})
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "pending"

    photo = client.post("/api/v1/work-orders/WO-010/photo-requests", json={"task_id": "T1", "prompt": "Wipe the windows"})
    assert photo.status_code == 200
    request_id = photo.get_json()["photo_request"]["request_id"]
    uploaded = client.post(f"/api/v1/photo-requests/{request_id}/upload?sample=true")
    assert uploaded.status_code == 200

    missing_note = client.post("/api/v1/work-orders/WO-010/reject", json={})
    assert missing_note.status_code == 400
    rejected = client.post("/api/v1/work-orders/WO-010/reject", json={"note": "Windows still dirty"})
    assert rejected.status_code == 200
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "detailing"
    tasks = rejected.get_json()["work_order"]["tasks"]
    assert all(item["status"] == "in_maintenance" for item in tasks)
    assert rejected.get_json()["work_order"]["reject_note"] == "Windows still dirty"
    reopened = next(item for item in rejected.get_json()["work_order"]["photo_requests"] if item["request_id"] == request_id)
    assert reopened["status"] == "pending"
    assert reopened["image_ref"] is None
    assert reopened["previous_image_ref"]

    client.patch("/api/v1/work-orders/WO-010/tasks/T1", json={"completed": True})
    client.patch("/api/v1/work-orders/WO-010/tasks/T2", json={"completed": True})
    signed = client.post("/api/v1/work-orders/WO-010/sign-off", json={"note": "Looks good"})
    assert signed.status_code == 200
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "idle"


def test_task_can_be_unchecked(client):
    tick = client.patch("/api/v1/work-orders/WO-010/tasks/T1", json={"completed": True})
    assert tick.status_code == 200
    untick = client.patch("/api/v1/work-orders/WO-010/tasks/T1", json={"completed": False})
    assert untick.status_code == 200
    task = next(item for item in untick.get_json()["work_order"]["tasks"] if item["task_id"] == "T1")
    assert task["completed"] is False
    assert task["status"] == "in_maintenance"
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "detailing"

    client.patch("/api/v1/work-orders/WO-010/tasks/T1", json={"completed": True})
    client.patch("/api/v1/work-orders/WO-010/tasks/T2", json={"completed": True})
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "pending"
    reopen = client.patch("/api/v1/work-orders/WO-010/tasks/T2", json={"completed": False})
    assert reopen.status_code == 200
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "detailing"


def test_add_and_remove_task(client):
    added = client.post("/api/v1/work-orders/WO-010/tasks", json={"title": "Vacuum the boot"})
    assert added.status_code == 200
    tasks = added.get_json()["work_order"]["tasks"]
    extra = next(item for item in tasks if item["title"] == "Vacuum the boot")
    removed = client.delete(f"/api/v1/work-orders/WO-010/tasks/{extra['task_id']}")
    assert removed.status_code == 200
    titles = [item["title"] for item in removed.get_json()["work_order"]["tasks"]]
    assert "Vacuum the boot" not in titles
    remaining = removed.get_json()["work_order"]["tasks"]
    first = client.delete(f"/api/v1/work-orders/WO-010/tasks/{remaining[0]['task_id']}")
    assert first.status_code == 200
    leftover = first.get_json()["work_order"]["tasks"]
    assert len(leftover) == 1
    last = client.delete(f"/api/v1/work-orders/WO-010/tasks/{leftover[0]['task_id']}")
    assert last.status_code == 200
    empty = last.get_json()["work_order"]
    assert empty["tasks"] == []
    assert empty["progress_label"] == "No tasks"
    assert empty["can_complete"] is True
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "detailing"
    sent = client.post("/api/v1/work-orders/WO-010/complete")
    assert sent.status_code == 200
    car = client.get("/api/v1/cars/L9-010").get_json()["car"]
    assert car["status"] == "pending"


def test_add_and_remove_detailer(client):
    created = client.post("/api/v1/detailers", json={"display_name": "Alex Wong", "role": "Tyre fitter"})
    assert created.status_code == 201
    detailer = created.get_json()["detailer"]
    assert detailer["display_name"] == "Alex Wong"
    assert detailer["role_label"] == "Tyre fitter"
    blocked = client.delete("/api/v1/detailers/DET-01")
    assert blocked.status_code == 409
    removed = client.delete(f"/api/v1/detailers/{detailer['detailer_id']}")
    assert removed.status_code == 200
    names = {item["display_name"] for item in client.get("/api/v1/detailers").get_json()["detailers"]}
    assert "Alex Wong" not in names


def test_reset_is_idempotent(client):
    first = client.post("/api/v1/demo/reset")
    second = client.post("/api/v1/demo/reset")
    assert first.status_code == 200
    assert second.status_code == 200
    stats = client.get("/api/v1/cars/stats").get_json()
    assert stats["total"] == 12
    assert stats["detailing"] == 2
    assert stats["pending"] == 1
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
        "list_drivers",
        "list_work_orders",
        "list_photo_requests",
        "get_fleet_telemetry",
        "get_margins_summary",
        "get_car_financials",
        "update_car_status",
        "request_photo_evidence",
        "simulate_random_photo_check",
        "assign_detailer_work_order",
        "complete_work_order_task",
        "complete_work_order",
        "sign_off_car",
        "reject_car",
        "add_work_order_task",
        "remove_work_order_task",
        "add_detailer",
        "remove_detailer",
        "log_car_cost",
        "update_inventory_view",
        "list_rentals",
        "get_rental",
        "create_rental",
        "log_rental_entry",
        "update_rental",
    }
    assert expected.issubset(names)
