"""API tests against SQLite (local development only).  Run: pytest -q"""
import base64
import os

import jwt
import pytest

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", "test-secret-" + "x" * 32)
os.environ.setdefault("ENCRYPTION_KEY", base64.b64encode(b"k" * 32).decode())
os.environ.setdefault("ADMIN_USERNAME", "admin")
os.environ.setdefault("ADMIN_PASSWORD", "AdminPass123")
os.environ.setdefault("COOKIE_SECURE", "true")

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Student, User  # noqa: E402

STUDENT = {"full_name": "Ali Khan", "roll_number": "bscs22001", "department": "Computer Science",
           "phone": "+92 300 1234567"}


@pytest.fixture()
def app(tmp_path):
    app = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}"})
    yield app
    with app.app_context():
        db.drop_all()


def client_for(app, username=None, password="Password123"):
    c = app.test_client()
    if username:
        c.post("/api/v1/auth/register", json={"username": username, "password": password})
        r = c.post("/api/v1/auth/login", json={"username": username, "password": password})
        assert r.status_code == 200
    return c


def test_health(app):
    r = app.test_client().get("/api/v1/health")
    assert r.status_code == 200
    d = r.get_json()["data"]
    assert d["database_reachable"] is True and d["hostname"] and d["ip"]


def test_register_validation_and_conflict(app):
    c = app.test_client()
    assert c.post("/api/v1/auth/register", json={"username": "ab", "password": "x"}).status_code == 400
    assert c.post("/api/v1/auth/register", data="not json").status_code == 400
    assert c.post("/api/v1/auth/register", json={"username": "alice", "password": "Password123"}).status_code == 201
    assert c.post("/api/v1/auth/register", json={"username": "alice", "password": "Password123"}).status_code == 409


def test_login_sets_secure_cookie_and_password_is_hashed(app):
    c = app.test_client()
    c.post("/api/v1/auth/register", json={"username": "bob", "password": "Password123"})
    assert c.post("/api/v1/auth/login", json={"username": "bob", "password": "wrong123x"}).status_code == 401
    r = c.post("/api/v1/auth/login", json={"username": "bob", "password": "Password123"})
    assert r.status_code == 200
    cookie = r.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=Strict" in cookie
    assert "access_token" not in r.get_json()["data"]  # token only in the cookie
    with app.app_context():
        u = User.query.filter_by(username="bob").one()
        assert u.password_hash.startswith("$2b$12$") and "Password123" not in u.password_hash


def test_me_and_401(app):
    assert app.test_client().get("/api/v1/auth/me").status_code == 401
    c = client_for(app, "carol")
    r = c.get("/api/v1/auth/me")
    assert r.status_code == 200 and r.get_json()["data"]["user"]["role"] == "user"


def test_forged_and_wrong_secret_tokens_rejected(app):
    c = app.test_client()
    forged = jwt.encode({"sub": "1", "role": "admin", "iss": "lab-api", "iat": 1, "exp": 9999999999},
                        "attacker-secret-attacker-secret-1234", algorithm="HS256")
    c.set_cookie("access_token", forged)
    assert c.get("/api/v1/auth/me").status_code == 401


def test_student_crud_encryption_and_roles(app):
    user = client_for(app, "dave")
    assert user.post("/api/v1/students", json={**STUDENT, "phone": "abc"}).status_code == 400
    r = user.post("/api/v1/students", json=STUDENT)
    assert r.status_code == 201
    sid = r.get_json()["data"]["id"]
    assert r.get_json()["data"]["phone"] == STUDENT["phone"]

    with app.app_context():
        stored = db.session.get(Student, sid).phone_enc
        assert stored.startswith("v1:") and "1234567" not in stored

    assert user.get("/api/v1/students").status_code == 200
    assert user.get("/api/v1/students/9999").status_code == 404
    assert user.put(f"/api/v1/students/{sid}", json={**STUDENT, "full_name": "Ali Raza"}).status_code == 200

    other = client_for(app, "eve")
    assert other.get(f"/api/v1/students/{sid}").status_code == 403
    assert other.get("/api/v1/students").get_json()["data"] == []

    assert user.delete(f"/api/v1/students/{sid}").status_code == 403  # admin-only
    assert user.get("/api/v1/admin/users").status_code == 403

    admin = client_for(app, "admin", "AdminPass123")
    assert len(admin.get("/api/v1/students").get_json()["data"]) == 1
    assert admin.get("/api/v1/admin/users").status_code == 200
    assert admin.delete(f"/api/v1/students/{sid}").status_code == 200
    assert admin.delete(f"/api/v1/students/{sid}").status_code == 404


def test_change_password(app):
    c = client_for(app, "frank")
    assert c.put("/api/v1/auth/password", json={"current_password": "nope12345", "new_password": "NewPass456"}).status_code == 400
    assert c.put("/api/v1/auth/password", json={"current_password": "Password123", "new_password": "NewPass456"}).status_code == 200
    c2 = app.test_client()
    assert c2.post("/api/v1/auth/login", json={"username": "frank", "password": "NewPass456"}).status_code == 200


def test_role_change_and_unknown_route(app):
    admin = client_for(app, "admin", "AdminPass123")
    client_for(app, "gina")
    with app.app_context():
        gid = User.query.filter_by(username="gina").one().id
    assert admin.patch(f"/api/v1/admin/users/{gid}", json={"role": "boss"}).status_code == 400
    assert admin.patch(f"/api/v1/admin/users/{gid}", json={"role": "admin"}).status_code == 200
    r = app.test_client().get("/api/v1/nope")
    assert r.status_code == 404 and r.get_json()["status"] == "error"
