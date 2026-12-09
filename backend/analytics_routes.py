"""backend/analytics_routes.py — dashboard KPIs and analytics aggregations.

Every number here is computed live from SQLite — nothing is hardcoded.
"""

from flask import Blueprint, jsonify, request
from database.db import get_connection

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api")


def _tariff(conn):
    row = conn.execute("SELECT value FROM system_settings WHERE key = 'tariff_inr_per_kwh'").fetchone()
    try:
        return float(row["value"]) if row else 8.5
    except (TypeError, ValueError):
        return 8.5


@analytics_bp.get("/dashboard")
def dashboard():
    conn = get_connection()
    tariff = _tariff(conn)

    machines = conn.execute("SELECT * FROM machines").fetchall()
    total_machines = len(machines)
    active_machines = sum(1 for m in machines if m["status"] == "active")

    total_kwh_row = conn.execute(
        "SELECT COALESCE(SUM(consumption_kwh),0) AS t, COALESCE(AVG(consumption_kwh),0) AS a "
        "FROM energy_readings WHERE recorded_at >= datetime('now','-1 day')"
    ).fetchone()
    total_kwh_24h = round(total_kwh_row["t"], 2)
    avg_kwh_24h = round(total_kwh_row["a"], 2)

    abnormal_machines = conn.execute(
        "SELECT COUNT(DISTINCT machine_id) AS c FROM alerts WHERE status != 'resolved'"
    ).fetchone()["c"]

    open_alerts = conn.execute("SELECT COUNT(*) AS c FROM alerts WHERE status = 'open'").fetchone()["c"]
    critical_alerts = conn.execute(
        "SELECT COUNT(*) AS c FROM alerts WHERE status != 'resolved' AND severity = 'critical'"
    ).fetchone()["c"]

    # 1. Hourly consumption (last 24h, bucketed by hour)
    hourly = conn.execute(
        """SELECT strftime('%Y-%m-%d %H:00', recorded_at) AS hour, SUM(consumption_kwh) AS total_kwh
           FROM energy_readings WHERE recorded_at >= datetime('now','-1 day')
           GROUP BY hour ORDER BY hour ASC"""
    ).fetchall()

    # 2. Daily/weekly trend (last 14 days)
    daily = conn.execute(
        """SELECT date(recorded_at) AS day, SUM(consumption_kwh) AS total_kwh
           FROM energy_readings WHERE recorded_at >= datetime('now','-14 days')
           GROUP BY day ORDER BY day ASC"""
    ).fetchall()

    # 3. Machine-wise consumption (last 24h)
    machine_wise = conn.execute(
        """SELECT machines.name, COALESCE(SUM(energy_readings.consumption_kwh),0) AS total_kwh
           FROM machines LEFT JOIN energy_readings
             ON energy_readings.machine_id = machines.id
             AND energy_readings.recorded_at >= datetime('now','-1 day')
           GROUP BY machines.id ORDER BY machines.name"""
    ).fetchall()

    # 4. Normal vs abnormal doughnut (last 7 days)
    norm_abn = conn.execute(
        """SELECT SUM(CASE WHEN is_abnormal=0 THEN 1 ELSE 0 END) AS normal_count,
                  SUM(CASE WHEN is_abnormal=1 THEN 1 ELSE 0 END) AS abnormal_count
           FROM energy_readings WHERE recorded_at >= datetime('now','-7 days')"""
    ).fetchone()

    # 5. Baseline vs actual, per machine (latest reading)
    baseline_vs_actual = []
    for m in machines:
        last = conn.execute(
            "SELECT consumption_kwh FROM energy_readings WHERE machine_id = ? "
            "ORDER BY recorded_at DESC LIMIT 1",
            (m["id"],),
        ).fetchone()
        baseline_vs_actual.append({
            "machine": m["name"],
            "baseline_kwh": m["baseline_kwh"],
            "actual_kwh": last["consumption_kwh"] if last else m["current_kwh"],
        })

    conn.close()

    return jsonify({
        "kpis": {
            "total_kwh_24h": total_kwh_24h,
            "total_machines": total_machines,
            "active_machines": active_machines,
            "abnormal_machines": abnormal_machines,
            "avg_kwh_24h": avg_kwh_24h,
            "estimated_cost_inr_24h": round(total_kwh_24h * tariff, 2),
            "open_alerts": open_alerts,
            "critical_alerts": critical_alerts,
            "tariff_inr_per_kwh": tariff,
        },
        "charts": {
            "hourly": [dict(r) for r in hourly],
            "daily": [dict(r) for r in daily],
            "machine_wise": [dict(r) for r in machine_wise],
            "normal_vs_abnormal": dict(norm_abn) if norm_abn else {"normal_count": 0, "abnormal_count": 0},
            "baseline_vs_actual": baseline_vs_actual,
        },
    })


@analytics_bp.get("/analytics/overview")
def analytics_overview():
    conn = get_connection()
    tariff = _tariff(conn)
    total = conn.execute(
        "SELECT COALESCE(SUM(consumption_kwh),0) AS t FROM energy_readings"
    ).fetchone()["t"]
    abnormal_events = conn.execute("SELECT COUNT(*) AS c FROM energy_readings WHERE is_abnormal=1").fetchone()["c"]
    peak = conn.execute(
        "SELECT machine_id, consumption_kwh, recorded_at FROM energy_readings "
        "ORDER BY consumption_kwh DESC LIMIT 5"
    ).fetchall()
    conn.close()
    return jsonify({
        "total_kwh_all_time": round(total, 2),
        "estimated_cost_inr_all_time": round(total * tariff, 2),
        "abnormal_events_total": abnormal_events,
        "peak_readings": [dict(r) for r in peak],
        "tariff_inr_per_kwh": tariff,
    })


@analytics_bp.get("/analytics/machines")
def analytics_machines():
    conn = get_connection()
    rows = conn.execute(
        """SELECT machines.id, machines.name, machines.category, machines.baseline_kwh,
                  COUNT(energy_readings.id) AS reading_count,
                  COALESCE(SUM(energy_readings.consumption_kwh),0) AS total_kwh,
                  COALESCE(AVG(energy_readings.consumption_kwh),0) AS avg_kwh,
                  COALESCE(MAX(energy_readings.consumption_kwh),0) AS peak_kwh,
                  SUM(energy_readings.is_abnormal) AS abnormal_count
           FROM machines LEFT JOIN energy_readings ON energy_readings.machine_id = machines.id
           GROUP BY machines.id ORDER BY total_kwh DESC"""
    ).fetchall()
    conn.close()
    return jsonify({"machines": [dict(r) for r in rows]})


@analytics_bp.get("/analytics/trends")
def analytics_trends():
    period = request.args.get("period", "daily")  # daily | weekly | monthly
    bucket = {"daily": "%Y-%m-%d", "weekly": "%Y-%W", "monthly": "%Y-%m"}.get(period, "%Y-%m-%d")
    conn = get_connection()
    rows = conn.execute(
        f"""SELECT strftime('{bucket}', recorded_at) AS bucket, SUM(consumption_kwh) AS total_kwh,
                   SUM(is_abnormal) AS abnormal_count
            FROM energy_readings GROUP BY bucket ORDER BY bucket ASC"""
    ).fetchall()
    conn.close()
    return jsonify({"period": period, "trend": [dict(r) for r in rows]})
