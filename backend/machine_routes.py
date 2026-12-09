"""backend/machine_routes.py — Machine CRUD + per-machine analytics."""

from flask import Blueprint, jsonify, request
from database.db import get_connection

machine_bp = Blueprint("machines", __name__, url_prefix="/api/machines")


def _row(r):
    return dict(r) if r else None


@machine_bp.get("")
def list_machines():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    conn = get_connection()
    sql = "SELECT * FROM machines WHERE 1=1"
    params = []
    if search:
        sql += " AND (name LIKE ? OR category LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY id ASC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify({"machines": [_row(r) for r in rows]})


@machine_bp.post("")
def create_machine():
    data = request.get_json(force=True, silent=True) or {}
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "General").strip()
    baseline_kwh = data.get("baseline_kwh")
    threshold_pct = data.get("threshold_pct", 30)
    status = data.get("status", "active")

    if not name:
        return jsonify({"error": "Machine name is required."}), 400
    try:
        baseline_kwh = float(baseline_kwh)
        if baseline_kwh <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "baseline_kwh must be a positive number."}), 400

    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO machines (name, category, baseline_kwh, threshold_pct, current_kwh, status)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (name, category, baseline_kwh, float(threshold_pct), baseline_kwh, status),
    )
    conn.commit()
    new_id = cur.lastrowid
    row = conn.execute("SELECT * FROM machines WHERE id = ?", (new_id,)).fetchone()
    conn.close()
    return jsonify({"machine": _row(row)}), 201


@machine_bp.get("/<int:machine_id>")
def get_machine(machine_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM machines WHERE id = ?", (machine_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Machine not found."}), 404
    readings = conn.execute(
        "SELECT * FROM energy_readings WHERE machine_id = ? ORDER BY recorded_at DESC LIMIT 100",
        (machine_id,),
    ).fetchall()
    alerts = conn.execute(
        "SELECT * FROM alerts WHERE machine_id = ? ORDER BY created_at DESC LIMIT 50",
        (machine_id,),
    ).fetchall()
    conn.close()
    return jsonify({
        "machine": _row(row),
        "readings": [_row(r) for r in readings],
        "alerts": [_row(a) for a in alerts],
    })


@machine_bp.put("/<int:machine_id>")
def update_machine(machine_id):
    data = request.get_json(force=True, silent=True) or {}
    conn = get_connection()
    row = conn.execute("SELECT * FROM machines WHERE id = ?", (machine_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Machine not found."}), 404

    name = data.get("name", row["name"])
    category = data.get("category", row["category"])
    status = data.get("status", row["status"])
    try:
        baseline_kwh = float(data.get("baseline_kwh", row["baseline_kwh"]))
        threshold_pct = float(data.get("threshold_pct", row["threshold_pct"]))
        if baseline_kwh <= 0:
            raise ValueError
    except (TypeError, ValueError):
        conn.close()
        return jsonify({"error": "baseline_kwh and threshold_pct must be positive numbers."}), 400

    conn.execute(
        """UPDATE machines SET name=?, category=?, baseline_kwh=?, threshold_pct=?, status=?
           WHERE id=?""",
        (name, category, baseline_kwh, threshold_pct, status, machine_id),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM machines WHERE id = ?", (machine_id,)).fetchone()
    conn.close()
    return jsonify({"machine": _row(updated)})


@machine_bp.delete("/<int:machine_id>")
def delete_machine(machine_id):
    conn = get_connection()
    row = conn.execute("SELECT id FROM machines WHERE id = ?", (machine_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Machine not found."}), 404
    conn.execute("DELETE FROM machines WHERE id = ?", (machine_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": machine_id})
