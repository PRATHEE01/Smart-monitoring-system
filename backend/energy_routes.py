"""backend/energy_routes.py — readings, trends, and the simulated data engine."""

import random
import threading
import time

from flask import Blueprint, jsonify, request

from database.db import get_connection
from backend.detection_engine import process_reading, InvalidReadingError

energy_bp = Blueprint("energy", __name__, url_prefix="/api")

# ---------------------------------------------------------------------------
# SIMULATION ENGINE
# This clearly-labelled simulator stands in for physical sensor hardware.
# It runs on a background thread inside the Flask process, generates a
# realistic random-walk reading per machine on each tick, and feeds every
# reading through the same detection_engine.process_reading() pipeline the
# manual/demo endpoints use — i.e. detection logic never differs by source.
# ---------------------------------------------------------------------------

_sim_lock = threading.Lock()
_sim_thread = None
_sim_stop_event = threading.Event()


def _get_setting(key, default=None, cast=str):
    conn = get_connection()
    row = conn.execute("SELECT value FROM system_settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    if row is None:
        return default
    try:
        return cast(row["value"])
    except (TypeError, ValueError):
        return default


def _set_setting(key, value):
    conn = get_connection()
    conn.execute(
        "INSERT INTO system_settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )
    conn.commit()
    conn.close()


def _simulation_loop(app):
    with app.app_context():
        while not _sim_stop_event.is_set():
            interval = _get_setting("simulation_interval_sec", 5, float)
            conn = get_connection()
            machines = conn.execute("SELECT * FROM machines WHERE status != 'offline'").fetchall()
            conn.close()
            for m in machines:
                baseline = m["baseline_kwh"]
                # Realistic random walk: small noise around baseline, with a
                # small chance of an elevated reading to occasionally
                # exercise the detection engine organically.
                noise = random.uniform(-0.08, 0.08) * baseline
                spike_roll = random.random()
                if spike_roll < 0.05:
                    reading = baseline * random.uniform(1.4, 1.9)   # rare abnormal spike
                elif spike_roll < 0.15:
                    reading = baseline * random.uniform(1.05, 1.25)  # mild rise
                else:
                    reading = max(0.1, baseline + noise)
                try:
                    process_reading(m["id"], round(reading, 3), source="simulated")
                except InvalidReadingError:
                    pass
            _sim_stop_event.wait(timeout=max(1.0, interval))


@energy_bp.post("/simulation/start")
def start_simulation():
    global _sim_thread
    from flask import current_app
    app_obj = current_app._get_current_object()
    with _sim_lock:
        if _sim_thread is not None and _sim_thread.is_alive():
            return jsonify({"status": "already_running"})
        _sim_stop_event.clear()
        _sim_thread = threading.Thread(target=_simulation_loop, args=(app_obj,), daemon=True)
        _sim_thread.start()
    _set_setting("simulation_running", "1")
    return jsonify({"status": "started"})


@energy_bp.post("/simulation/pause")
def pause_simulation():
    _sim_stop_event.set()
    _set_setting("simulation_running", "0")
    return jsonify({"status": "paused"})


@energy_bp.get("/simulation/status")
def simulation_status():
    running = _sim_thread is not None and _sim_thread.is_alive() and not _sim_stop_event.is_set()
    return jsonify({
        "running": running,
        "interval_sec": _get_setting("simulation_interval_sec", 5, float),
    })


@energy_bp.post("/simulation/demo")
def run_demo_scenario():
    """Judge Demonstration Mode: force a controlled abnormal reading on a
    chosen machine (defaults to CNC Machine) rising from its baseline to a
    clearly abnormal value, and run it through the real detection pipeline."""
    data = request.get_json(force=True, silent=True) or {}
    conn = get_connection()
    machine_id = data.get("machine_id")
    if machine_id:
        machine = conn.execute("SELECT * FROM machines WHERE id = ?", (machine_id,)).fetchone()
    else:
        machine = conn.execute("SELECT * FROM machines ORDER BY id ASC LIMIT 1").fetchone()
    conn.close()
    if machine is None:
        return jsonify({"error": "No machine available for demo."}), 404

    baseline = machine["baseline_kwh"]
    demo_reading = round(baseline * 1.8, 3)  # e.g. 5 -> 9 kWh, +80%, as in the spec's example
    result = process_reading(machine["id"], demo_reading, source="demo")
    return jsonify({
        "machine": dict(machine),
        "result": result,
        "narrative": [
            f"Selected demo machine: {machine['name']} (baseline {baseline} kWh/hour).",
            f"Simulated reading forced to {demo_reading} kWh/hour.",
            f"Deviation calculated: {result['evaluation']['deviation_pct']:+}% "
            f"against a {machine['threshold_pct']}% threshold.",
            f"Detection engine verdict: {result['evaluation']['severity'].upper()}"
            f"{' — alert generated and stored.' if result['alert'] else ' — no alert needed.'}",
        ],
    })


# ---------------------------------------------------------------------------
# READINGS
# ---------------------------------------------------------------------------

@energy_bp.get("/energy/readings")
def list_readings():
    machine_id = request.args.get("machine_id", type=int)
    limit = request.args.get("limit", default=200, type=int)
    conn = get_connection()
    sql = "SELECT * FROM energy_readings WHERE 1=1"
    params = []
    if machine_id:
        sql += " AND machine_id = ?"
        params.append(machine_id)
    sql += " ORDER BY recorded_at DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify({"readings": [dict(r) for r in rows]})


@energy_bp.post("/energy/readings")
def create_reading():
    """Manual energy reading input."""
    data = request.get_json(force=True, silent=True) or {}
    machine_id = data.get("machine_id")
    consumption_kwh = data.get("consumption_kwh")
    try:
        machine_id = int(machine_id)
        consumption_kwh = float(consumption_kwh)
    except (TypeError, ValueError):
        return jsonify({"error": "machine_id (int) and consumption_kwh (number) are required."}), 400

    try:
        result = process_reading(machine_id, consumption_kwh, source="manual")
    except InvalidReadingError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(result), 201


@energy_bp.get("/energy/trends")
def energy_trends():
    """Daily consumption trend for the last N days (default 7), optionally
    filtered by machine."""
    days = request.args.get("days", default=7, type=int)
    machine_id = request.args.get("machine_id", type=int)
    conn = get_connection()
    sql = """
        SELECT date(recorded_at) AS day, SUM(consumption_kwh) AS total_kwh,
               AVG(consumption_kwh) AS avg_kwh, COUNT(*) AS reading_count,
               SUM(is_abnormal) AS abnormal_count
        FROM energy_readings
        WHERE recorded_at >= datetime('now', ?)
    """
    params = [f"-{days} days"]
    if machine_id:
        sql += " AND machine_id = ?"
        params.append(machine_id)
    sql += " GROUP BY date(recorded_at) ORDER BY day ASC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify({"trend": [dict(r) for r in rows], "days": days})


@energy_bp.post("/detection/check")
def manual_detection_check():
    """Run the detection engine against an arbitrary baseline/reading pair
    without touching the database — used by the API docs 'try it' panel."""
    data = request.get_json(force=True, silent=True) or {}
    from backend.detection_engine import evaluate_reading
    try:
        baseline = float(data.get("baseline_kwh"))
        actual = float(data.get("actual_kwh"))
        threshold_pct = float(data.get("threshold_pct", 30))
    except (TypeError, ValueError):
        return jsonify({"error": "baseline_kwh, actual_kwh and threshold_pct must be numbers."}), 400
    try:
        return jsonify(evaluate_reading(baseline, actual, threshold_pct))
    except InvalidReadingError as e:
        return jsonify({"error": str(e)}), 400


@energy_bp.get("/detection/history")
def detection_history():
    machine_id = request.args.get("machine_id", type=int)
    conn = get_connection()
    sql = "SELECT * FROM energy_readings WHERE is_abnormal = 1"
    params = []
    if machine_id:
        sql += " AND machine_id = ?"
        params.append(machine_id)
    sql += " ORDER BY recorded_at DESC LIMIT 200"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify({"history": [dict(r) for r in rows]})
