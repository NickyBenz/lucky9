from flask import Flask

from app.routes.agent import bp as agent_bp
from app.routes.cars import bp as cars_bp
from app.routes.demo import bp as demo_bp
from app.routes.detailers import bp as detailers_bp
from app.routes.events import bp as events_bp
from app.routes.financials import bp as financials_bp
from app.routes.health import bp as health_bp
from app.routes.photo_requests import bp as photo_bp
from app.routes.rentals import bp as rentals_bp
from app.routes.telemetry import bp as telemetry_bp
from app.routes.work_orders import bp as work_orders_bp


def register_blueprints(app: Flask) -> None:
    prefix = "/api/v1"
    app.register_blueprint(health_bp, url_prefix=prefix)
    app.register_blueprint(cars_bp, url_prefix=prefix)
    app.register_blueprint(detailers_bp, url_prefix=prefix)
    app.register_blueprint(work_orders_bp, url_prefix=prefix)
    app.register_blueprint(photo_bp, url_prefix=prefix)
    app.register_blueprint(telemetry_bp, url_prefix=prefix)
    app.register_blueprint(financials_bp, url_prefix=prefix)
    app.register_blueprint(rentals_bp, url_prefix=prefix)
    app.register_blueprint(demo_bp, url_prefix=prefix)
    app.register_blueprint(events_bp, url_prefix=prefix)
    app.register_blueprint(agent_bp, url_prefix=prefix)
