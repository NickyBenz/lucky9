from __future__ import annotations

from flask import Flask, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request", details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}


class NotFoundError(APIError):
    def __init__(self, message: str = "Resource not found", details: dict | None = None):
        super().__init__(message, 404, "not_found", details)


class ConflictError(APIError):
    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message, 409, "conflict", details)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        payload = {"error": {"code": err.code, "message": err.message, "details": err.details}}
        return jsonify(payload), err.status_code

    @app.errorhandler(ValidationError)
    def handle_validation(err: ValidationError):
        payload = {
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
                "details": {"issues": err.errors()},
            }
        }
        return jsonify(payload), 400

    @app.errorhandler(HTTPException)
    def handle_http(err: HTTPException):
        payload = {"error": {"code": err.name.lower().replace(" ", "_"), "message": err.description, "details": {}}}
        return jsonify(payload), err.code or 500

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        app.logger.exception("Unhandled error: %s", err)
        payload = {"error": {"code": "internal_error", "message": "An unexpected error occurred", "details": {}}}
        return jsonify(payload), 500
