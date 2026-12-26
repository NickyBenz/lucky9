from flask import Blueprint, jsonify, request

from app.errors import NotFoundError
from app.repositories import detailers
from app.schemas.requests import DetailerCreateRequest
from app.services.detailer_service import create_detailer, enrich_detailer, remove_detailer
from app.services.work_order_service import list_work_orders

bp = Blueprint("detailers", __name__)


def _with_orders(detailer: dict) -> dict:
    orders = list_work_orders(detailer_id=detailer["detailer_id"])
    item = enrich_detailer(detailer)
    item["work_orders"] = orders
    item["open_work_orders"] = [w for w in orders if w["status"] == "open"]
    return item


@bp.get("/detailers")
def list_detailers():
    orders = list_work_orders()
    by_detailer: dict[str, list] = {}
    for order in orders:
        by_detailer.setdefault(order["detailer_id"], []).append(order)
    rows = []
    for detailer in detailers.list_all():
        item = enrich_detailer(detailer)
        item_orders = by_detailer.get(detailer["detailer_id"], [])
        item["work_orders"] = item_orders
        item["open_work_orders"] = [order for order in item_orders if order["status"] == "open"]
        rows.append(item)
    return jsonify({"detailers": rows})


@bp.post("/detailers")
def post_detailer():
    body = DetailerCreateRequest.model_validate(request.get_json(force=True) or {})
    detailer = create_detailer(body.display_name, body.role, body.default_tasks)
    return jsonify({"detailer": _with_orders(detailer)}), 201


@bp.delete("/detailers/<detailer_id>")
def delete_detailer(detailer_id: str):
    return jsonify(remove_detailer(detailer_id))


@bp.get("/detailers/<detailer_id>")
def get_detailer(detailer_id: str):
    detailer = detailers.get(detailer_id)
    if not detailer:
        raise NotFoundError(f"Detailer {detailer_id} was not found")
    orders = list_work_orders(detailer_id=detailer_id)
    return jsonify({"detailer": enrich_detailer(detailer), "work_orders": orders})


@bp.get("/detailers/<detailer_id>/work-orders")
def detailer_work_orders(detailer_id: str):
    detailer = detailers.get(detailer_id)
    if not detailer:
        raise NotFoundError(f"Detailer {detailer_id} was not found")
    return jsonify({"detailer": enrich_detailer(detailer), "work_orders": list_work_orders(detailer_id=detailer_id)})
