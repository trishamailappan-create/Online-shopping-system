"""Application factory for NavaKart Online Shopping System."""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from app.config import CONFIG_MAP, ProductionConfig
from app.extensions import csrf, db, limiter, login_manager


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    env = config_name or os.getenv("FLASK_ENV", "development").lower()
    config_cls = CONFIG_MAP.get(env, CONFIG_MAP["development"])

    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_cls)

    if config_cls is ProductionConfig:
        secret = os.getenv("SECRET_KEY") or app.config.get("SECRET_KEY", "")
        if not secret or secret == "dev-insecure-change-me-in-env" or len(secret) < 32:
            raise RuntimeError(
                "SECRET_KEY must be set to a strong random string (>= 32 chars) in production."
            )
        app.config["SECRET_KEY"] = secret

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    _configure_logging(app)
    _init_extensions(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_security_headers(app)
    _register_template_context(app)

    @app.route("/health")
    def health_check():
        return jsonify({"status": "ok", "app": app.config["APP_NAME"]}), 200

    return app


def _init_extensions(app: Flask) -> None:
    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    limiter.init_app(app)


def _register_blueprints(app: Flask) -> None:
    from app.blueprints.account import account_bp
    from app.blueprints.admin import admin_bp
    from app.blueprints.api import api_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.cart import cart_bp
    from app.blueprints.checkout import checkout_bp
    from app.blueprints.shop import shop_bp

    app.register_blueprint(shop_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(cart_bp)
    app.register_blueprint(checkout_bp, url_prefix="/checkout")
    app.register_blueprint(account_bp, url_prefix="/account")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_bp, url_prefix="/api")


def _configure_logging(app: Flask) -> None:
    if app.testing:
        return

    log_level = getattr(logging, str(app.config["LOG_LEVEL"]).upper(), logging.INFO)
    log_path = Path(app.config["LOG_FILE"])
    log_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    )
    file_handler = RotatingFileHandler(
        log_path, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(log_level)

    if not any(isinstance(h, RotatingFileHandler) for h in app.logger.handlers):
        app.logger.addHandler(file_handler)
    app.logger.setLevel(log_level)


def _wants_json_response() -> bool:
    return request.path.startswith("/api/") or (
        request.accept_mimetypes.best == "application/json"
        and request.accept_mimetypes["application/json"]
        > request.accept_mimetypes["text/html"]
    )


def _error_payload(code: str, message: str, status: int):
    if _wants_json_response():
        return jsonify({"error": {"code": code, "message": message}}), status
    return (
        render_template(
            "errors/error.html",
            status_code=status,
            error_code=code,
            error_message=message,
        ),
        status,
    )


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(CSRFError)
    def handle_csrf_error(exc: CSRFError):
        app.logger.warning(
            "CSRF validation failed on %s %s (user=%s)",
            request.method,
            request.path,
            _current_user_id(),
        )
        return _error_payload(
            "CSRF_INVALID",
            "Security token is missing or expired. Please refresh and try again.",
            400,
        )

    @app.errorhandler(400)
    def handle_bad_request(exc: HTTPException):
        return _error_payload(
            "BAD_REQUEST",
            exc.description or "The request could not be processed.",
            400,
        )

    @app.errorhandler(401)
    def handle_unauthorized(exc: HTTPException):
        return _error_payload(
            "UNAUTHORIZED",
            "Authentication is required to access this resource.",
            401,
        )

    @app.errorhandler(403)
    def handle_forbidden(exc: HTTPException):
        app.logger.warning(
            "Forbidden access attempt on %s %s (user=%s)",
            request.method,
            request.path,
            _current_user_id(),
        )
        return _error_payload(
            "FORBIDDEN",
            "You do not have permission to access this resource.",
            403,
        )

    @app.errorhandler(404)
    def handle_not_found(exc: HTTPException):
        return _error_payload(
            "NOT_FOUND",
            "The requested page or resource was not found.",
            404,
        )

    @app.errorhandler(429)
    def handle_rate_limit(exc: HTTPException):
        app.logger.warning(
            "Rate limit exceeded on %s %s (ip=%s)",
            request.method,
            request.path,
            request.remote_addr,
        )
        return _error_payload(
            "RATE_LIMITED",
            "Too many requests. Please wait a minute and try again.",
            429,
        )

    @app.errorhandler(413)
    def handle_payload_too_large(exc: HTTPException):
        return _error_payload(
            "FILE_TOO_LARGE",
            "Uploaded file exceeds the maximum allowed size of 2 MB.",
            400,
        )

    @app.errorhandler(500)
    def handle_internal_error(exc: Exception):
        db.session.rollback()
        app.logger.exception(
            "Unhandled server error on %s %s (user=%s)",
            request.method,
            request.path,
            _current_user_id(),
        )
        return _error_payload(
            "INTERNAL_ERROR",
            "An unexpected error occurred. Please try again later.",
            500,
        )


def _register_security_headers(app: Flask) -> None:
    @app.after_request
    def apply_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data:; "
            "script-src 'self'; "
            "frame-ancestors 'none';",
        )
        if app.config.get("ENABLE_HSTS"):
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response


def _register_template_context(app: Flask) -> None:
    @app.context_processor
    def inject_globals():
        return {
            "APP_NAME": app.config["APP_NAME"],
            "CURRENCY_SYMBOL": app.config["CURRENCY_SYMBOL"],
            "DELIVERY_FEE": app.config["DELIVERY_FEE"],
            "FREE_DELIVERY_THRESHOLD": app.config["FREE_DELIVERY_THRESHOLD"],
            "cart_count": 0,
        }


def _current_user_id() -> str:
    try:
        if current_user and getattr(current_user, "is_authenticated", False):
            return str(current_user.get_id())
    except Exception:
        pass
    return "anonymous"
