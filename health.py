import logging
import socket
from datetime import datetime, timezone

from flask import Blueprint, current_app
from sqlalchemy import text

from ..extensions import db
from ..responses import ok

bp = Blueprint("health", __name__, url_prefix="/api/v1")
log = logging.getLogger("lab.health")


def _host_ip() -> str:
    # Do NOT use gethostbyname(gethostname()): on Ubuntu it returns 127.0.1.1.
    configured = current_app.config.get("HOST_IP")
    if configured:
        return configured
    # Fallback (Docker): the source address the kernel would use for an outbound packet.
    # UDP connect() sends no packet; it only selects a route and a source IP.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return "unknown"


def database_reachable() -> bool:
    try:
        db.session.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # noqa: BLE001 - any failure means "not reachable"
        db.session.rollback()
        log.warning("database not reachable: %s", exc.__class__.__name__)
        return False


@bp.get("/health")
def health():
    return ok({
        "service": "lab-api",
        "hostname": socket.gethostname(),
        "ip": _host_ip(),
        "database_reachable": database_reachable(),
        "time": datetime.now(timezone.utc).isoformat(),
    })
