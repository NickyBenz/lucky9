from flask import Blueprint, jsonify, request

from app.schemas.requests import CompleteTaskRequest, PhotoRequestCreate
from app.services.photo_service import create_photo_request
from app.services.work_order_service import complete_work_order, get_work_order, list_work_orders, set_task

bp = Blueprint("work_orders", __name__)


@bp.get("/work-orders")
def list_all():
    return jsonify(
        {
            "work_orders": list_work_orders(
                car_id=request.args.get("car_id"),
                detailer_id=request.args.get("detailer_id"),
                status=request.args.get("status"),
            )
        }
    )


@bp.get("/work-orders/<work_order_id>")
def get_one(work_order_id: str):
    return jsonify({"work_order": get_work_order(work_order_id)})


@bp.patch("/work-orders/<work_order_id>/tasks/<task_id>")
def patch_task(work_order_id: str, task_id: str):
    body = CompleteTaskRequest.model_validate(request.get_json(force=True) or {})
    return jsonify({"work_order": set_task(work_order_id, task_id, body.completed)})


@bp.post("/work-orders/<work_order_id>/complete")
def complete(work_order_id: str):
    return jsonify(complete_work_order(work_order_id))


@bp.post("/work-orders/<work_order_id>/photo-requests")
def request_photo(work_order_id: str):
    body = PhotoRequestCreate.model_validate(request.get_json(force=True) or {})
    return jsonify({"photo_request": create_photo_request(work_order_id, body.prompt, body.requested_by)})
