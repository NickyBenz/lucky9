from flask import Blueprint, jsonify, request

from app.services.photo_service import list_photo_requests, simulate_random_request, upload_photo

bp = Blueprint("photo_requests", __name__)


@bp.get("/photo-requests")
def list_all():
    return jsonify(
        {
            "photo_requests": list_photo_requests(
                car_id=request.args.get("car_id"),
                status=request.args.get("status"),
                work_order_id=request.args.get("work_order_id"),
            )
        }
    )


@bp.post("/photo-requests/simulate-random")
def simulate():
    return jsonify({"photo_request": simulate_random_request()})


@bp.post("/photo-requests/<request_id>/upload")
def upload(request_id: str):
    use_sample = str(request.form.get("sample") or request.args.get("sample") or "").lower() in {"1", "true", "yes"}
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        use_sample = use_sample or bool(payload.get("sample"))
    file = request.files.get("photo") or request.files.get("file") or request.files.get("image")
    return jsonify({"photo_request": upload_photo(request_id, file=file, use_sample=use_sample)})
