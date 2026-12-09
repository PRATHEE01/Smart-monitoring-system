"""backend/alert_routes.py — alert listing, acknowledge, resolve."""

from flask import Blueprint, jsonify, request
from database.db import get_connection

alert_bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")


@alert_bp.get("")
def list_alerts():
    severity = request.args.get("severity", "").strip()
    status = request.args.get("status", "").strip()
    machine_id = request.args.get("machine_id", type=int)
    search = request.args.get("search", "").strip()

    conn = get_connection()
    sql = """
        SELECT alerts.*, machines.name AS machine_name, machines.category AS machine_category
        FROM alerts JOIN machines ON machines.id = alerts.machine_id
        WHERE 1=1
    """
    params = []
    if severity:
        sql += " AND alerts.severity = ?"
        params.append(severity)
    if status:
        sql += " AND alerts.status = ?"
        params.append(status)
    if machine_id:
        sql += " AND alerts.machine_id = ?"
        params.append(machine_id)
    if search:
        sql += " AND machines.name LIKE ?"
        params.append(f"%{search}%")
    sql += " ORDER BY alerts.created_at DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify({"alerts": [dict(r) for r in rows]})


@alert_bp.put("/<int:alert_id>/acknowledge")
def acknowledge_alert(alert_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Alert not found."}), 404
    conn.execute(
        "UPDATE alerts SET status='acknowledged', acknowledged_at=datetime('now') WHERE id=?",
        (alert_id,),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
    conn.close()
    return jsonify({"alert": dict(updated)})


@alert_bp.put("/<int:alert_id>/resolve")
def resolve_alert(alert_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Alert not found."}), 404
    conn.execute(
        "UPDATE alerts SET status='resolved', resolved_at=datetime('now') WHERE id=?",
        (alert_id,),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
    conn.close()
    return jsonify({"alert": dict(updated)})
