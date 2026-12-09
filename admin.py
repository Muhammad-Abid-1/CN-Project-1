import logging

from flask import Blueprint, g
from sqlalchemy import func

from ..extensions import db
from ..models import Student, User
from ..responses import ApiError, ok
from ..security import admin_required
from ..validation import json_body

bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")
log = logging.getLogger("lab.admin")


@bp.get("/users")
@admin_required
def list_users():
    counts = dict(
        db.session.query(Student.owner_id, func.count(Student.id)).group_by(Student.owner_id).all()
    )
    users = User.query.order_by(User.id).all()
    return ok([{**u.to_dict(), "records": counts.get(u.id, 0)} for u in users])


@bp.patch("/users/<int:user_id>")
@admin_required
def change_role(user_id: int):
    role = json_body().get("role")
    if role not in ("user", "admin"):
        raise ApiError(400, "VALIDATION_ERROR", "Invalid input", {"role": "Must be 'user' or 'admin'"})
    user = db.session.get(User, user_id)
    if user is None:
        raise ApiError(404, "NOT_FOUND", f"User {user_id} not found")
    if user.id == g.user.id and role != "admin":
        raise ApiError(400, "CANNOT_DEMOTE_SELF", "You cannot remove your own admin role")
    user.role = role
    db.session.commit()
    log.info("admin=%s set role of %s to %s", g.user.username, user.username, role)
    return ok(user.to_dict(), 200, "Role updated")
