from app.agent.orchestrator import _step_label, _windows_from_payload


def test_step_label_includes_target():
    assert _step_label("get_car", {"car_id": "L9-010"}) == "Checking the car: L9-010"
    assert _step_label("list_rentals", {}) == "Checking rented cars"


def test_windows_from_car_and_rental_payloads():
    car_windows = _windows_from_payload(
        "get_car",
        {"car": {"car_id": "L9-009", "plate": "LX 1109", "make": "Nissan", "model": "Sentra"}},
    )
    assert car_windows[0]["kind"] == "car"
    assert car_windows[0]["href"] == "/?car=L9-009"

    rental_windows = _windows_from_payload(
        "get_rental",
        {"rental": {"rental_id": "RENT-001", "plate": "RX 2201", "margin": 550}},
    )
    assert rental_windows[0]["kind"] == "rental"
    assert rental_windows[0]["id"] == "RENT-001"

    order_windows = _windows_from_payload(
        "assign_detailer_work_order",
        {
            "car": {"car_id": "L9-006", "plate": "LX 1106"},
            "work_order": {"work_order_id": "WO-013", "car_id": "L9-006", "progress_label": "0/6"},
        },
    )
    kinds = [window["kind"] for window in order_windows]
    assert kinds == ["car", "work_order"]
