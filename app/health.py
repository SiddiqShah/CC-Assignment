"""Health check endpoint used by Jenkins, GitHub Actions and Azure availability tests."""
from flask import Blueprint, current_app, jsonify

from .db import get_db

bp = Blueprint("health", __name__)


@bp.route("/health")
def health():
    try:
        get_db().execute("SELECT 1")
        db_ok = True
    except Exception:  # pragma: no cover - only hit when the DB is broken
        db_ok = False
    body = {
        "status": "ok" if db_ok else "degraded",
        "database": "ok" if db_ok else "error",
        "version": current_app.config["APP_VERSION"],
        "environment": current_app.config["APP_ENV"],
    }
    return jsonify(body), 200 if db_ok else 503
