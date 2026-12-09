from flask import Blueprint, g

from ..extensions import db
from ..models import Student
from ..responses import ApiError, ok
from ..security import admin_required, login_required
from ..validation import DEPARTMENTS, json_body, validate_student

bp = Blueprint("students", __name__, url_prefix="/api/v1/students")


def _get_owned_or_404(student_id: int) -> Student:
    student = db.session.get(Student, student_id)
    if student is None:
        raise ApiError(404, "NOT_FOUND", f"Student record {student_id} not found")
    if g.user.role != "admin" and student.owner_id != g.user.id:
        raise ApiError(403, "FORBIDDEN", "You can only access your own records")
    return student


@bp.get("/departments")
def departments():
    return ok(list(DEPARTMENTS))


@bp.get("")
@login_required
def list_students():
    # ORM only: SQLAlchemy builds parameterised SQL, never string concatenation.
    query = Student.query.order_by(Student.created_at.desc())
    if g.user.role != "admin":
        query = query.filter(Student.owner_id == g.user.id)
    return ok([s.to_dict() for s in query.all()])


@bp.post("")
@login_required
def create_student():
    fields = validate_student(json_body())
    student = Student(
        owner_id=g.user.id,
        full_name=fields["full_name"],
        roll_number=fields["roll_number"],
        department=fields["department"],
    )
    student.set_phone(fields["phone"])  # encrypted before it reaches the database
    db.session.add(student)
    db.session.commit()
    return ok(student.to_dict(), 201, "Student registered")


@bp.get("/<int:student_id>")
@login_required
def get_student(student_id: int):
    return ok(_get_owned_or_404(student_id).to_dict())


@bp.put("/<int:student_id>")
@login_required
def update_student(student_id: int):
    student = _get_owned_or_404(student_id)
    fields = validate_student(json_body())  # PUT = full replacement, all fields required
    student.full_name = fields["full_name"]
    student.roll_number = fields["roll_number"]
    student.department = fields["department"]
    student.set_phone(fields["phone"])
    db.session.commit()
    return ok(student.to_dict(), 200, "Student updated")


@bp.delete("/<int:student_id>")
@admin_required  # admin-only route
def delete_student(student_id: int):
    student = db.session.get(Student, student_id)
    if student is None:
        raise ApiError(404, "NOT_FOUND", f"Student record {student_id} not found")
    db.session.delete(student)
    db.session.commit()
    return ok({"id": student_id}, 200, "Student deleted")
