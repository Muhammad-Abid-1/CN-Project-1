"""Server-side input validation. The frontend also validates, but only this counts."""
import re

from flask import request

from .responses import ApiError

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,32}$")
ROLL_RE = re.compile(r"^[A-Za-z0-9-]{3,20}$")
PHONE_RE = re.compile(r"^\+?[0-9][0-9 -]{6,18}[0-9]$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,99}$")
DEPARTMENTS = (
    "Computer Science",
    "Software Engineering",
    "Data Science",
    "Electrical Engineering",
    "Economics",
    "Management",
)


def json_body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a JSON object (Content-Type: application/json)")
    return data


def _str(data: dict, key: str) -> str:
    value = data.get(key, "")
    return value.strip() if isinstance(value, str) else ""


def check_password(pw, field: str, errors: dict):
    if not isinstance(pw, str) or len(pw) < 8:
        errors[field] = "Password must be at least 8 characters"
    elif len(pw.encode("utf-8")) > 72:  # bcrypt only uses the first 72 bytes
        errors[field] = "Password must be at most 72 bytes"
    elif not (re.search(r"[A-Za-z]", pw) and re.search(r"[0-9]", pw)):
        errors[field] = "Password must contain letters and digits"


def validate_registration(data: dict) -> tuple[str, str]:
    errors = {}
    username = _str(data, "username").lower()
    if not USERNAME_RE.match(username):
        errors["username"] = "3-32 characters: lowercase letters, digits, underscore"
    password = data.get("password")
    check_password(password, "password", errors)
    if errors:
        raise ApiError(400, "VALIDATION_ERROR", "Invalid input", errors)
    return username, password


def validate_student(data: dict) -> dict:
    errors = {}
    cleaned = {
        "full_name": _str(data, "full_name"),
        "roll_number": _str(data, "roll_number").upper(),
        "department": _str(data, "department"),
        "phone": _str(data, "phone"),
    }
    if not NAME_RE.match(cleaned["full_name"]):
        errors["full_name"] = "2-100 characters, letters, spaces, . ' -"
    if not ROLL_RE.match(cleaned["roll_number"]):
        errors["roll_number"] = "3-20 characters: letters, digits, dash"
    if cleaned["department"] not in DEPARTMENTS:
        errors["department"] = "Must be one of: " + ", ".join(DEPARTMENTS)
    if not PHONE_RE.match(cleaned["phone"]):
        errors["phone"] = "8-20 characters: digits, spaces, dashes, optional leading +"
    if errors:
        raise ApiError(400, "VALIDATION_ERROR", "Invalid input", errors)
    return cleaned
