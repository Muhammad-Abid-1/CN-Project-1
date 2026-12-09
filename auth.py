import logging

from flask import Blueprint, g, request

from ..extensions import db
from ..models import User
from ..responses import ApiError, ok
from ..security import (
    burn_password_check,
    clear_auth_cookie,
    hash_password,
    issue_token,
    login_required,
    set_auth_cookie,
    verify_password,
)
from ..validation import check_password, json_body, validate_registration

bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")
log = logging.getLogger("lab.auth")


@bp.post("/register")
def register():
    username, password = validate_registration(json_body())
    if User.query.filter_by(username=username).first():
        raise ApiError(409, "USERNAME_TAKEN", "That username is already registered")
    user = User(username=username, password_hash=hash_password(password), role="user")
    db.session.add(user)
    db.session.commit()
    log.info("registered user=%s from %s", username, request.remote_addr)
    return ok(user.to_dict(), 201, "Account created")


@bp.post("/login")
def login():
    data = json_body()
    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
        raise ApiError(400, "VALIDATION_ERROR", "username and password are required")

    user = User.query.filter_by(username=username.strip().lower()).first()
    if user is None:
        burn_password_check(password)
        valid = False
    else:
        valid = verify_password(password, user.password_hash)
    if not valid:
        log.warning("failed login user=%s from %s", username, request.remote_addr)
        # Same message for unknown user and wrong password (no user enumeration).
        raise ApiError(401, "INVALID_CREDENTIALS", "Invalid username or password")

    token, expires = issue_token(user)
    resp = ok({"user": user.to_dict(), "expires_at": expires.isoformat()}, 200, "Logged in")
    set_auth_cookie(resp, token, expires)
    log.info("login user=%s from %s", user.username, request.remote_addr)
    return resp


@bp.post("/logout")
def logout():
    resp = ok(None, 200, "Logged out")
    clear_auth_cookie(resp)
    return resp


@bp.get("/me")
@login_required
def me():
    # The frontend cannot read the HttpOnly cookie, so it asks who it is here.
    return ok({"user": g.user.to_dict(), "expires_at": g.claims["exp"]})


@bp.put("/password")
@login_required
def change_password():
    data = json_body()
    current = data.get("current_password")
    new = data.get("new_password")
    errors = {}
    if not isinstance(current, str) or not current:
        errors["current_password"] = "Current password is required"
    check_password(new, "new_password", errors)
    if not errors and current == new:
        errors["new_password"] = "New password must be different"
    if errors:
        raise ApiError(400, "VALIDATION_ERROR", "Invalid input", errors)
    if not verify_password(current, g.user.password_hash):
        raise ApiError(400, "WRONG_PASSWORD", "Current password is incorrect",
                       {"current_password": "Incorrect password"})
    g.user.password_hash = hash_password(new)
    db.session.commit()
    log.info("password changed user=%s", g.user.username)
    return ok(None, 200, "Password changed")
