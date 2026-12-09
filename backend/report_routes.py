"""backend/report_routes.py — report generation and CSV export, from live DB records."""

import csv
import io

from flask import Blueprint, jsonify, request, Response
from database.db import get_connection

report_bp = Blueprint("reports", __name__, url_prefix="/api/reports")

PERIOD_WINDOWS = {"daily": "-1 day", "weekly": "-7 days", "monthly": "-30 days"}


def _tariff(conn):
    row = conn.execute("SELECT value FROM system_settings WHERE key='tariff_inr_per_kwh'").fetchone()
    try:
        return float(row["value"]) if row else 8.5
    except (TypeError, ValueError):
        return 8.5


def _build_report(report_type, machine_id, start_date, end_date):
    conn = get_connection()
    tariff = _tariff(conn)

    sql = "SELECT * FROM energy_readings WHERE 1=1"
    params = []
    if start_date:
        sql += " AND date(recorded_at) >= date(?)"
        params.append(start_date)
    if end_date:
        sql += " AND date(recorded_at) <= date(?)"
        params.append(end_date)
    if not start_date and not end_date and report_type in PERIOD_WINDOWS:
        sql += " AND recorded_at >= datetime('now', ?)"
        params.append(PERIOD_WINDOWS[report_type])
    if machine_id:
        sql += " AND machine_id = ?"
        params.append(machine_id)
    sql += " ORDER BY recorded_at ASC"

    readings = conn.execute(sql, params).fetchall()

    machines = {m["id"]: dict(m) for m in conn.execute("SELECT * FROM machines").fetchall()}
    conn.close()

    total_kwh = sum(r["consumption_kwh"] for r in readings)
    abnormal_count = sum(r["is_abnormal"] for r in readings)
    avg_kwh = round(total_kwh / len(readings), 3) if readings else 0

    by_machine = {}
    for r in readings:
        mid = r["machine_id"]
        by_machine.setdefault(mid, {
            "machine_id": mid,
            "machine_name": machines.get(mid, {}).get("name", f"Machine {mid}"),
            "total_kwh": 0.0,
            "reading_count": 0,
            "abnormal_count": 0,
        })
        by_machine[mid]["total_kwh"] += r["consumption_kwh"]
        by_machine[mid]["reading_count"] += 1
        by_machine[mid]["abnormal_count"] += r["is_abnormal"]

    for v in by_machine.values():
        v["total_kwh"] = round(v["total_kwh"], 3)

    return {
        "report_type": report_type,
        "machine_id": machine_id,
        "date_range": {"start": start_date, "end": end_date},
        "total_kwh": round(total_kwh, 3),
        "average_kwh": avg_kwh,
        "abnormal_event_count": abnormal_count,
        "estimated_cost_inr": round(total_kwh * tariff, 2),
        "tariff_inr_per_kwh": tariff,
        "reading_count": len(readings),
        "machine_breakdown": list(by_machine.values()),
        "readings": [dict(r) for r in readings],
    }


@report_bp.get("")
def generate_report():
    report_type = request.args.get("type", "weekly")  # daily | weekly | monthly | machine | abnormal
    machine_id = request.args.get("machine_id", type=int)
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    report = _build_report(report_type, machine_id, start_date, end_date)
    if report_type == "abnormal":
        report["readings"] = [r for r in report["readings"] if r["is_abnormal"]]
    return jsonify(report)


@report_bp.get("/export")
def export_report_csv():
    report_type = request.args.get("type", "weekly")
    machine_id = request.args.get("machine_id", type=int)
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    report = _build_report(report_type, machine_id, start_date, end_date)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Smart Energy Monitoring Report"])
    writer.writerow(["Type", report_type])
    writer.writerow(["Total kWh", report["total_kwh"]])
    writer.writerow(["Average kWh", report["average_kwh"]])
    writer.writerow(["Abnormal Events", report["abnormal_event_count"]])
    writer.writerow(["Estimated Cost (INR)", report["estimated_cost_inr"]])
    writer.writerow([])
    writer.writerow(["Machine Breakdown"])
    writer.writerow(["Machine", "Total kWh", "Readings", "Abnormal Events"])
    for m in report["machine_breakdown"]:
        writer.writerow([m["machine_name"], m["total_kwh"], m["reading_count"], m["abnormal_count"]])
    writer.writerow([])
    writer.writerow(["Reading Log"])
    writer.writerow(["Timestamp", "Machine ID", "Consumption kWh", "Baseline kWh", "Deviation %", "Severity"])
    for r in report["readings"]:
        writer.writerow([
            r["recorded_at"], r["machine_id"], r["consumption_kwh"],
            r["baseline_kwh"], r["deviation_pct"], r["severity"],
        ])

    filename = f"energy_report_{report_type}.csv"
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
