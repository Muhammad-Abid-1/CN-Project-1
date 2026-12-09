from datetime import datetime, timezone

from flask import current_app

from .extensions import db

PHONE_AAD = "students.phone"


def _now():
    return datetime.now(timezone.utc)


def _iso(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(100), nullable=False)  # bcrypt, never the plain password
    role = db.Column(db.String(10), nullable=False, default="user")  # "user" | "admin"
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)

    students = db.relationship("Student", back_populates="owner", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "created_at": _iso(self.created_at),
        }


class Student(db.Model):
    """The form: Student Registration. `phone` is encrypted at rest."""

    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(60), nullable=False)
    phone_enc = db.Column(db.Text, nullable=False)  # AES-256-GCM ciphertext
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)

    owner = db.relationship("User", back_populates="students")

    def set_phone(self, phone: str):
        self.phone_enc = current_app.extensions["field_cipher"].encrypt(phone, PHONE_AAD)

    def get_phone(self) -> str:
        return current_app.extensions["field_cipher"].decrypt(self.phone_enc, PHONE_AAD)

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "roll_number": self.roll_number,
            "department": self.department,
            "phone": self.get_phone(),  # decrypted by the backend only
            "owner": self.owner.username if self.owner else None,
            "created_at": _iso(self.created_at),
            "updated_at": _iso(self.updated_at),
        }
