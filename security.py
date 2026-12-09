"""Password hashing (bcrypt), JWT issue/verify, and auth/role middleware."""
import logging
from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
import jwt
from flask import current_app, g, request

from .extensions import db
from .models import User
from .responses import ApiError

log = logging.getLogger("lab.auth")

JWT_ALG = "HS256"
JWT_ISSUER = "lab-api"
_dummy_hash: bytes | None = None


# ---------- passwords ----------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except ValueError:
        return False


def burn_password_check(password: str) -> None:
    """Spend the same time as a real check so unknown usernames are not revealed by timing."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt(rounds=12))
    bcrypt.checkpw(password.encode("utf-8"), _dummy_hash)


# ---------- JWT ----------
def issue_token(user: User) -> tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=current_app.config["JWT_EXPIRES_MINUTES"])
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "iss": JWT_ISSUER,
        "iat": now,
        "exp": expires,
    }
    token = jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm=JWT_ALG)
    return token, expires


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET"],
        algorithms=[JWT_ALG],  # never accept "none" or another algorithm
        issuer=JWT_ISSUER,
        options={"require": ["exp", "iat", "sub", "iss"]},
    )


def set_auth_cookie(resp, token: str, expires: datetime):
    resp.set_cookie(
        current_app.config["JWT_COOKIE_NAME"],
        token,
        max_age=int((expires - datetime.now(timezone.utc)).total_seconds()),
        httponly=True,  # JavaScript cannot read it
        secure=current_app.config["COOKIE_SECURE"],  # only sent over HTTPS
        samesite="Strict",  # not sent on cross-site requests (CSRF protection)
        path="/",
    )


def clear_auth_cookie(resp):
    resp.delete_cookie(
        current_app.config["JWT_COOKIE_NAME"],
        path="/",
        httponly=True,
        secure=current_app.config["COOKIE_SECURE"],
        samesite="Strict",
    )


# ---------- middleware ----------
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = request.cookies.get(current_app.config["JWT_COOKIE_NAME"])
        if not token:
            raise ApiError(401, "NOT_AUTHENTICATED", "You must be logged in")
        try:
            claims = decode_token(token)
        except jwt.ExpiredSignatureError:
            raise ApiError(401, "TOKEN_EXPIRED", "Your session has expired, please log in again")
        except jwt.InvalidTokenError as exc:
            log.warning("rejected token from %s: %s", request.remote_addr, exc)
            raise ApiError(401, "INVALID_TOKEN", "Invalid session token")
        try:
            user = db.session.get(User, int(claims["sub"]))
        except (TypeError, ValueError):
            user = None
        if user is None:
            raise ApiError(401, "INVALID_TOKEN", "User no longer exists")
        g.user = user
        g.claims = claims
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    @wraps(view)
    def check_role(*args, **kwargs):
        # Role is read from the database, so a demoted admin loses access immediately.
        if g.user.role != "admin":
            log.warning("403 user=%s tried admin route %s %s", g.user.username, request.method, request.path)
            raise ApiError(403, "FORBIDDEN", "Admin role required")
        return view(*args, **kwargs)

    return login_required(check_role)
