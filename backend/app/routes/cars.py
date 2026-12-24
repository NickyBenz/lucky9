from flask import Blueprint, jsonify, request

from app.repositories import drivers, status_history
from app.schemas.requests import AssignDriverRequest, InventoryViewRequest, PhotoRequestCreate, SendToDetailerRequest, StatusUpdateRequest
from app.services.car_service import assign_driver, car_detail, return_car, send_to_detailer, update_status
from app.services.catalog import get_enriched_car
from app.services.inventory_service import filter_cars, inventory_stats
from app.services.photo_service import create_photo_request_for_car
from app.errors import NotFoundError

bp = Blueprint("cars", __name__)


def _filters_from_request() -> dict:
    keys = [
        "make",
        "model",
        "year",
        "colour",
        "status",
        "detailer",
        "detailer_id",
        "driver",
        "driver_id",
        "q",
        "search",
        "clean_overdue",
        "service_overdue",
        "clean_due",
        "service_due",
        "needs_attention",
    ]
    filters = {}
    for key in keys:
        if key in request.args:
            filters[key] = request.args.get(key)
    return filters


@bp.get("/cars")
def list_cars():
    sort = request.args.get("sort")
    cars = filter_cars(_filters_from_request(), sort=sort)
    return jsonify({"cars": cars, "count": len(cars)})


@bp.get("/cars/stats")
def stats():
    return jsonify(inventory_stats(_filters_from_request()))


@bp.get("/cars/<car_id>")
def get_car(car_id: str):
    return jsonify(car_detail(car_id))


@bp.get("/cars/<car_id>/history")
def history(car_id: str):
    car = get_enriched_car(car_id)
    if not car:
        raise NotFoundError(f"Car {car_id} was not found")
    return jsonify({"car_id": car["car_id"], "history": status_history.list_for_car(car["car_id"])})


@bp.post("/cars/<car_id>/update-status")
def post_update_status(car_id: str):
    body = StatusUpdateRequest.model_validate(request.get_json(force=True) or {})
    result = update_status(
        car_id,
        body.status,
        driver_id=body.driver_id,
        detailer_id=body.detailer_id,
        override=body.override,
        reason=body.reason,
    )
    return jsonify(result)


@bp.post("/cars/<car_id>/send-to-detailer")
def post_send_to_detailer(car_id: str):
    body = SendToDetailerRequest.model_validate(request.get_json(force=True) or {})
    return jsonify(send_to_detailer(car_id, body.detailer_id, body.reason, body.tasks))


@bp.post("/cars/<car_id>/assign-driver")
def post_assign_driver(car_id: str):
    body = AssignDriverRequest.model_validate(request.get_json(force=True) or {})
    return jsonify(assign_driver(car_id, body.driver_id))


@bp.post("/cars/<car_id>/return-car")
def post_return_car(car_id: str):
    return jsonify(return_car(car_id))


@bp.get("/drivers")
def list_drivers():
    return jsonify({"drivers": drivers.list_all()})


@bp.post("/cars/<car_id>/photo-requests")
def post_car_photo_request(car_id: str):
    body = PhotoRequestCreate.model_validate(request.get_json(force=True) or {})
    return jsonify({"photo_request": create_photo_request_for_car(car_id, body.prompt or "", body.requested_by, task_id=body.task_id)})


@bp.post("/inventory/view")
def inventory_view():
    body = InventoryViewRequest.model_validate(request.get_json(force=True) or {})
    payload = {
        "sort": body.sort,
        "group_by": body.group_by,
        "filters": body.filters or {},
        "flag_overdue": bool(body.flag_overdue),
    }
    from app.services.event_bus import event_bus

    event_bus.publish("inventory.view", payload)
    return jsonify({"ok": True, "ui_action": payload})
