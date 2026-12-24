from flask import Blueprint, jsonify, request

from app.schemas.requests import AddTaskRequest, CompleteTaskRequest, PhotoRequestCreate, ReviewRequest
from app.services.photo_service import create_photo_request
from app.services.work_order_service import (
    add_task,
    complete_work_order,
    get_work_order,
    list_work_orders,
    reject_car,
    remove_task,
    set_task,
    sign_off_car,
)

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


@bp.post("/work-orders/<work_order_id>/tasks")
def post_task(work_order_id: str):
    body = AddTaskRequest.model_validate(request.get_json(force=True) or {})
    return jsonify({"work_order": add_task(work_order_id, body.title)})


@bp.delete("/work-orders/<work_order_id>/tasks/<task_id>")
def delete_task(work_order_id: str, task_id: str):
    return jsonify({"work_order": remove_task(work_order_id, task_id)})


@bp.post("/work-orders/<work_order_id>/sign-off")
def post_sign_off(work_order_id: str):
    body = ReviewRequest.model_validate(request.get_json(silent=True) or {})
    return jsonify(sign_off_car(work_order_id, body.note))


@bp.post("/work-orders/<work_order_id>/reject")
def post_reject(work_order_id: str):
    body = ReviewRequest.model_validate(request.get_json(silent=True) or {})
    return jsonify(reject_car(work_order_id, body.note))


@bp.post("/work-orders/<work_order_id>/photo-requests")
def request_photo(work_order_id: str):
    body = PhotoRequestCreate.model_validate(request.get_json(force=True) or {})
    return jsonify({"photo_request": create_photo_request(work_order_id, body.prompt, body.requested_by, task_id=body.task_id)})
