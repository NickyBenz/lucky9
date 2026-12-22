from flask import Blueprint, jsonify

from app.errors import NotFoundError
from app.repositories import detailers
from app.services.work_order_service import list_work_orders

bp = Blueprint("detailers", __name__)


@bp.get("/detailers")
def list_detailers():
    items = []
    for detailer in detailers.list_all():
        orders = list_work_orders(detailer_id=detailer["detailer_id"])
        item = dict(detailer)
        item["work_orders"] = orders
        item["open_work_orders"] = [w for w in orders if w["status"] == "open"]
        items.append(item)
    return jsonify({"detailers": items})


@bp.get("/detailers/<detailer_id>")
def get_detailer(detailer_id: str):
    detailer = detailers.get(detailer_id)
    if not detailer:
        raise NotFoundError(f"Detailer {detailer_id} was not found")
    orders = list_work_orders(detailer_id=detailer_id)
    return jsonify({"detailer": detailer, "work_orders": orders})


@bp.get("/detailers/<detailer_id>/work-orders")
def detailer_work_orders(detailer_id: str):
    detailer = detailers.get(detailer_id)
    if not detailer:
        raise NotFoundError(f"Detailer {detailer_id} was not found")
    return jsonify({"detailer": detailer, "work_orders": list_work_orders(detailer_id=detailer_id)})
