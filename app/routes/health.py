from datetime import datetime
from flask import Blueprint, jsonify
from sqlalchemy import text
from app.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/api/health/database")
def database_health():
    """Public health-check endpoint. Returns DB status without exposing credentials."""
    try:
        db.session.execute(text("SELECT 1"))
        db_url = db.engine.url
        db_type = db_url.get_backend_name() if hasattr(db_url, 'get_backend_name') else str(db_url).split("+")[0].split(":")[0]
        return jsonify({
            "status": "ok",
            "database": "connected",
            "db_type": db_type,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }), 200
    except Exception as e:
        return jsonify({
            "status": "error",
            "database": "unreachable",
            "error": "connection failed",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }), 503


@health_bp.route("/api/health")
def app_health():
    """Application health check."""
    return jsonify({"status": "ok", "app": "NEXORA CRM", "timestamp": datetime.utcnow().isoformat() + "Z"}), 200
