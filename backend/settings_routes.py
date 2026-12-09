"""backend/settings_routes.py — system settings, persisted in SQLite."""

from flask import Blueprint, jsonify, request
from database.db import get_connection

settings_bp = Blueprint("settings", __name__, url_prefix="/api/settings")

ALLOWED_KEYS = {
    "default_threshold_pct", "tariff_inr_per_kwh", "simulation_interval_sec",
    "simulation_running", "notifications_enabled",
}


@settings_bp.get("")
def get_settings():
    conn = get_connection()
    rows = conn.execute("SELECT key, value FROM system_settings").fetchall()
    conn.close()
    return jsonify({r["key"]: r["value"] for r in rows})


@settings_bp.put("")
def update_settings():
    data = request.get_json(force=True, silent=True) or {}
    unknown = [k for k in data if k not in ALLOWED_KEYS]
    if unknown:
        return jsonify({"error": f"Unknown setting(s): {', '.join(unknown)}"}), 400

    conn = get_connection()
    for key, value in data.items():
        conn.execute(
            "INSERT INTO system_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
    conn.commit()

    # Applying a new default threshold also updates machines that have never
    # been individually customised is intentionally NOT automatic — per-machine
    # thresholds are deliberately independent so this doesn't silently
    # override an engineer's per-machine tuning.

    rows = conn.execute("SELECT key, value FROM system_settings").fetchall()
    conn.close()
    return jsonify({r["key"]: r["value"] for r in rows})
