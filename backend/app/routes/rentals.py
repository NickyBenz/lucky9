from flask import Blueprint, jsonify, request

from app.schemas.requests import RentalCreateRequest, RentalEntryRequest, RentalUpdateRequest
from app.services.rental_service import (
    create_rental,
    delete_entry,
    get_rental,
    list_rentals,
    log_entry,
    rentals_summary,
    update_rental,
)

bp = Blueprint("rentals", __name__)


@bp.get("/rentals")
def list_all():
    status = request.args.get("status")
    period = request.args.get("period")
    rows = list_rentals(status=status, period=period)
    return jsonify({"rentals": rows, "count": len(rows)})


@bp.get("/rentals/summary")
def summary():
    period = request.args.get("period")
    return jsonify(rentals_summary(period))


@bp.get("/rentals/<rental_id>")
def one(rental_id: str):
    return jsonify({"rental": get_rental(rental_id)})


@bp.post("/rentals")
def create():
    body = RentalCreateRequest.model_validate(request.get_json(force=True) or {})
    rental = create_rental(
        owner_name=body.owner_name,
        plate=body.plate,
        driver_name=body.driver_name,
        starts_at=body.starts_at,
        ends_at=body.ends_at,
        rent_hkd=body.rent_hkd,
        make=body.make,
        model=body.model,
        year=body.year,
        colour=body.colour,
        owner_phone=body.owner_phone,
        driver_phone=body.driver_phone,
    )
    return jsonify({"ok": True, "rental": rental})


@bp.post("/rentals/<rental_id>/entries")
def post_entry(rental_id: str):
    body = RentalEntryRequest.model_validate(request.get_json(force=True) or {})
    return jsonify(log_entry(rental_id, body.kind, body.amount_hkd, date=body.date, note=body.note))


@bp.delete("/rentals/<rental_id>/entries/<entry_id>")
def remove_entry(rental_id: str, entry_id: str):
    return jsonify(delete_entry(rental_id, entry_id))


@bp.post("/rentals/<rental_id>/update")
def post_update(rental_id: str):
    body = RentalUpdateRequest.model_validate(request.get_json(force=True) or {})
    rental = update_rental(rental_id, ends_at=body.ends_at, end=body.end, ended_at=body.ended_at)
    return jsonify({"ok": True, "rental": rental})
