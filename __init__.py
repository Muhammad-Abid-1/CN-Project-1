"""Flask application factory for the lab REST API."""
import logging
import threading

import click
from flask import Flask, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import load_config
from .crypto import FieldCipher
from .extensions import db
from .responses import ApiError, error_response
from .routes import register_blueprints

log = logging.getLogger("lab")
_schema_lock = threading.Lock()

HTTP_CODES = {
    400: "BAD_REQUEST",
    401: "NOT_AUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
}


def create_app(overrides: dict | None = None) -> Flask:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.from_mapping(load_config())
    app.json.sort_keys = False  # keep the documented key order in responses
    if overrides:
        app.config.update(overrides)

    # Nginx is the only client: trust one hop of X-Forwarded-For / -Proto / -Host,
    # so request.remote_addr is the real browser IP and the scheme is https.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    app.extensions["field_cipher"] = FieldCipher(app.config["ENCRYPTION_KEY"])
    app.extensions["schema_ready"] = False
    db.init_app(app)

    register_blueprints(app)
    _register_error_handlers(app)
    _register_cli(app)

    @app.before_request
    def _lazy_schema():
        if not app.extensions["schema_ready"]:
            init_schema(app)

    @app.after_request
    def _no_store(resp):
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    with app.app_context():
        init_schema(app)
        # Gunicorn forks workers after this point (preload_app): do not share connections.
        db.engine.dispose()
    return app


def init_schema(app: Flask) -> None:
    """Create tables and the bootstrap admin. Tolerates the database being down at start-up."""
    with _schema_lock:
        if app.extensions["schema_ready"]:
            return
        try:
            db.create_all()
            _bootstrap_admin(app)
            app.extensions["schema_ready"] = True
            log.info("database schema ready")
        except Exception as exc:  # noqa: BLE001
            db.session.rollback()
            log.warning("database not ready yet (%s); will retry on next request", exc.__class__.__name__)


def _bootstrap_admin(app: Flask) -> None:
    from .models import User
    from .security import hash_password

    username, password = app.config["ADMIN_USERNAME"], app.config["ADMIN_PASSWORD"]
    if not username or not password:
        return
    if User.query.filter_by(username=username).first() is None:
        db.session.add(User(username=username, password_hash=hash_password(password), role="admin"))
        db.session.commit()
        log.info("created bootstrap admin user=%s", username)


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def _api_error(exc: ApiError):
        return error_response(exc.status, exc.code, exc.message, exc.details)

    @app.errorhandler(HTTPException)
    def _http_error(exc: HTTPException):
        return error_response(exc.code, HTTP_CODES.get(exc.code, "HTTP_ERROR"), exc.description)

    @app.errorhandler(Exception)
    def _unhandled(exc: Exception):
        db.session.rollback()
        log.exception("unhandled error on %s %s", request.method, request.path)
        # Never leak stack traces or internals to the client.
        return error_response(500, "INTERNAL_ERROR", "Internal server error")


def _register_cli(app: Flask) -> None:
    @app.cli.command("create-admin")
    @click.argument("username")
    @click.password_option()
    def create_admin(username, password):
        """Create an admin user (prompts for the password)."""
        from .models import User
        from .security import hash_password

        username = username.strip().lower()
        if User.query.filter_by(username=username).first():
            raise click.ClickException("user already exists; use promote-admin")
        db.session.add(User(username=username, password_hash=hash_password(password), role="admin"))
        db.session.commit()
        click.echo(f"admin {username} created")

    @app.cli.command("promote-admin")
    @click.argument("username")
    def promote_admin(username):
        """Give an existing user the admin role."""
        from .models import User

        user = User.query.filter_by(username=username.strip().lower()).first()
        if user is None:
            raise click.ClickException("no such user")
        user.role = "admin"
        db.session.commit()
        click.echo(f"{user.username} is now admin")
