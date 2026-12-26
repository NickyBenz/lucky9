from flask import Blueprint, jsonify, request

from app.schemas.requests import CostLogRequest
from app.services.financial_service import car_financials, list_periods, log_cost, margins_summary

bp = Blueprint("financials", __name__)


@bp.get("/financials")
def summary():
    period = request.args.get("period") or "2026-11"
    return jsonify(margins_summary(period))


@bp.get("/financials/periods")
def periods():
    return jsonify(list_periods())


@bp.get("/financials/<car_id>")
def one(car_id: str):
    period = request.args.get("period") or "2026-11"
    return jsonify(car_financials(car_id, period))


@bp.post("/financials/costs")
def post_cost():
    body = CostLogRequest.model_validate(request.get_json(force=True) or {})
    return jsonify(
        log_cost(
            body.car_id,
            body.category,
            body.amount_hkd,
            date=body.date,
            note=body.note,
            period=body.period,
        )
    )
