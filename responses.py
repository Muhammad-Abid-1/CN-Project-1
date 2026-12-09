"""One consistent JSON envelope for every response.

Success: {"status": "success", "data": ..., "message": "..."}
Error:   {"status": "error", "error": {"code": "...", "message": "...", "details": {...}}}
"""
from flask import jsonify


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def ok(data=None, status: int = 200, message: str | None = None):
    body = {"status": "success", "data": data}
    if message:
        body["message"] = message
    resp = jsonify(body)
    resp.status_code = status
    return resp


def error_response(status: int, code: str, message: str, details: dict | None = None):
    err = {"code": code, "message": message}
    if details:
        err["details"] = details
    resp = jsonify({"status": "error", "error": err})
    resp.status_code = status
    return resp
