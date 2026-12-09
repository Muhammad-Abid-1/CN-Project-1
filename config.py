"""Configuration loaded from environment variables only.

No secret (DB password, JWT secret, encryption key) is ever hard-coded here.
"""
import os
from urllib.parse import quote_plus


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} is required but not set")
    return value


def _bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _database_uri() -> str:
    # DATABASE_URL overrides everything (used for local development with SQLite only).
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    user = _required("DB_USER")
    password = _required("DB_PASSWORD")
    host = os.environ.get("DB_HOST", "127.0.0.1")  # TCP, not the Unix socket
    port = os.environ.get("DB_PORT", "5432")
    name = _required("DB_NAME")
    return f"postgresql+psycopg2://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{quote_plus(name)}"


def load_config() -> dict:
    uri = _database_uri()
    engine_options = {"pool_pre_ping": True}
    if uri.startswith("postgresql"):
        # Fail fast so /health can report the database as unreachable quickly.
        engine_options["connect_args"] = {"connect_timeout": 3}

    return {
        "SQLALCHEMY_DATABASE_URI": uri,
        "SQLALCHEMY_ENGINE_OPTIONS": engine_options,
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "JWT_SECRET": _required("JWT_SECRET"),
        "JWT_EXPIRES_MINUTES": int(os.environ.get("JWT_EXPIRES_MINUTES", "15")),
        "JWT_COOKIE_NAME": os.environ.get("JWT_COOKIE_NAME", "access_token"),
        # Must stay true in every deployment; only set false for plain-HTTP local dev.
        "COOKIE_SECURE": _bool("COOKIE_SECURE", True),
        "ENCRYPTION_KEY": _required("ENCRYPTION_KEY"),
        "HOST_IP": os.environ.get("HOST_IP", "").strip(),
        "ADMIN_USERNAME": os.environ.get("ADMIN_USERNAME", "").strip().lower(),
        "ADMIN_PASSWORD": os.environ.get("ADMIN_PASSWORD", ""),
        "MAX_CONTENT_LENGTH": 64 * 1024,
    }
