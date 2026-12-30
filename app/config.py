"""Application configuration classes loaded from environment variables."""

from __future__ import annotations

import os
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _build_mysql_uri() -> str:
    explicit = os.getenv("DATABASE_URL")
    if explicit:
        return explicit

    user = quote_plus(os.getenv("DB_USER", "navakart_user"))
    password = quote_plus(os.getenv("DB_PASSWORD", ""))
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "navakart_db")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}?charset=utf8mb4"


class BaseConfig:
    """Shared settings across all environments."""

    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-insecure-change-me-in-env")

    # Database
    SQLALCHEMY_DATABASE_URI: str = _build_mysql_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    # Security: Cookies & CSRF
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE: bool = _as_bool(os.getenv("SESSION_COOKIE_SECURE"), False)
    REMEMBER_COOKIE_HTTPONLY: bool = True
    REMEMBER_COOKIE_SAMESITE: str = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    REMEMBER_COOKIE_SECURE: bool = _as_bool(os.getenv("SESSION_COOKIE_SECURE"), False)
    PERMANENT_SESSION_LIFETIME: timedelta = timedelta(
        hours=int(os.getenv("PERMANENT_SESSION_LIFETIME_HOURS", "24"))
    )
    WTF_CSRF_ENABLED: bool = True
    WTF_CSRF_TIME_LIMIT: int = 3600

    # Rate Limiting
    RATELIMIT_STORAGE_URI: str = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED: bool = True

    # Uploads
    UPLOAD_FOLDER: str = str(
        (BASE_DIR / os.getenv("UPLOAD_FOLDER", "app/static/uploads")).resolve()
    )
    MAX_CONTENT_LENGTH: int = int(os.getenv("MAX_CONTENT_LENGTH_MB", "2")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS: frozenset[str] = frozenset({"jpg", "jpeg", "png", "webp"})
    ALLOWED_IMAGE_MIME_TYPES: frozenset[str] = frozenset(
        {"image/jpeg", "image/png", "image/webp"}
    )

    # Store Business Rules (Decimal arithmetic — never float)
    APP_NAME: str = "NavaKart"
    CURRENCY_CODE: str = os.getenv("CURRENCY_CODE", "INR")
    CURRENCY_SYMBOL: str = os.getenv("CURRENCY_SYMBOL", "₹")
    DELIVERY_FEE: Decimal = Decimal(os.getenv("DELIVERY_FEE", "50.00"))
    FREE_DELIVERY_THRESHOLD: Decimal = Decimal(
        os.getenv("FREE_DELIVERY_THRESHOLD", "499.00")
    )
    MAX_QTY_PER_ITEM: int = int(os.getenv("MAX_QTY_PER_ITEM", "10"))
    PRODUCTS_PER_PAGE: int = int(os.getenv("PRODUCTS_PER_PAGE", "12"))

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = str((BASE_DIR / os.getenv("LOG_FILE", "logs/navakart.log")).resolve())

    # Proxy / HTTPS
    ENABLE_HSTS: bool = False


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG: bool = True
    TESTING: bool = False


class TestingConfig(BaseConfig):
    """Automated pytest configuration."""

    DEBUG: bool = False
    TESTING: bool = True
    WTF_CSRF_ENABLED: bool = True
    RATELIMIT_ENABLED: bool = True
    SQLALCHEMY_DATABASE_URI: str = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS: dict = {}
    SESSION_COOKIE_SECURE: bool = False
    REMEMBER_COOKIE_SECURE: bool = False


class ProductionConfig(BaseConfig):
    """Hardened production configuration for Gunicorn behind HTTPS."""

    DEBUG: bool = False
    TESTING: bool = False
    SESSION_COOKIE_SECURE: bool = True
    REMEMBER_COOKIE_SECURE: bool = True
    ENABLE_HSTS: bool = True


CONFIG_MAP: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
