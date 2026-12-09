"""
backend/detection_engine.py

The core intelligence of the Smart Energy Monitoring system.

This is a deliberately SIMPLE, EXPLAINABLE, rule-based algorithm rather
than a black-box ML model, because for an industrial alerting system the
most valuable property is that every flagged event can be justified in
one sentence to a plant engineer.

Rule
----
threshold_kwh = baseline_kwh * (1 + threshold_pct / 100)
deviation_pct = (actual_kwh - baseline_kwh) / baseline_kwh * 100

severity:
    normal    -> actual_kwh <= threshold_kwh
    warning   -> threshold_kwh < actual_kwh <= baseline_kwh * (1 + 2 * threshold_pct / 100)
    critical  -> actual_kwh >  baseline_kwh * (1 + 2 * threshold_pct / 100)

Worked example (matches the brief's own test cases):
    baseline = 5 kWh, threshold_pct = 30  -> threshold = 6.5 kWh
    4.8 kWh -> normal   (below baseline)
    5.5 kWh -> normal   (above baseline, below threshold)
    6.5 kWh -> normal   (exactly at threshold; must EXCEED to flag)
    9.0 kWh -> abnormal, deviation = +80%, severity = critical
"""

from database.db import get_connection


class InvalidReadingError(ValueError):
    pass


def evaluate_reading(baseline_kwh: float, actual_kwh: float, threshold_pct: float = 30.0) -> dict:
    """Pure function: given a baseline, an actual reading and a threshold
    percentage, return the full explainable evaluation. No I/O here so it
    is trivial to unit test."""

    if baseline_kwh is None or baseline_kwh <= 0:
        raise InvalidReadingError("Baseline consumption must be a positive number (division by zero guard).")
    if actual_kwh is None or actual_kwh < 0:
        raise InvalidReadingError("Actual consumption cannot be negative.")

    threshold_kwh = round(baseline_kwh * (1 + threshold_pct / 100.0), 3)
    critical_kwh = round(baseline_kwh * (1 + 2 * threshold_pct / 100.0), 3)
    deviation_pct = round((actual_kwh - baseline_kwh) / baseline_kwh * 100.0, 2)

    if actual_kwh <= threshold_kwh:
        severity = "normal"
        is_abnormal = False
        reason = (
            f"Reading {actual_kwh} kWh is within the allowed threshold of {threshold_kwh} kWh "
            f"({threshold_pct}% above the {baseline_kwh} kWh baseline). Deviation {deviation_pct:+}%."
        )
    elif actual_kwh <= critical_kwh:
        severity = "warning"
        is_abnormal = True
        reason = (
            f"Reading {actual_kwh} kWh exceeds the threshold of {threshold_kwh} kWh "
            f"({threshold_pct}% above baseline {baseline_kwh} kWh) by {deviation_pct - threshold_pct:.2f} "
            f"percentage points. Deviation {deviation_pct:+}% — flagged WARNING."
        )
    else:
        severity = "critical"
        is_abnormal = True
        reason = (
            f"Reading {actual_kwh} kWh is more than double the allowed deviation "
            f"(critical line {critical_kwh} kWh) above baseline {baseline_kwh} kWh. "
            f"Deviation {deviation_pct:+}% — flagged CRITICAL."
        )

    return {
        "baseline_kwh": baseline_kwh,
        "actual_kwh": actual_kwh,
        "threshold_pct": threshold_pct,
        "threshold_kwh": threshold_kwh,
        "critical_kwh": critical_kwh,
        "deviation_pct": deviation_pct,
        "severity": severity,
        "is_abnormal": is_abnormal,
        "reason": reason,
    }


def process_reading(machine_id: int, actual_kwh: float, source: str = "simulated") -> dict:
    """Full pipeline used by the API/simulation engine:
      1. Load the machine's current baseline + threshold from the DB.
      2. Evaluate the reading with evaluate_reading().
      3. Persist the reading row.
      4. If abnormal, create an alert row (idempotent per-reading via UNIQUE(reading_id)).
      5. Update the machine's current_kwh / last_reading_at.
    Returns a dict with the stored reading and alert (if any).
    """
    conn = get_connection()
    machine = conn.execute("SELECT * FROM machines WHERE id = ?", (machine_id,)).fetchone()
    if machine is None:
        conn.close()
        raise InvalidReadingError(f"Machine {machine_id} does not exist.")

    result = evaluate_reading(machine["baseline_kwh"], actual_kwh, machine["threshold_pct"])

    cur = conn.execute(
        """INSERT INTO energy_readings
           (machine_id, consumption_kwh, baseline_kwh, threshold_kwh, deviation_pct,
            is_abnormal, severity, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            machine_id, actual_kwh, result["baseline_kwh"], result["threshold_kwh"],
            result["deviation_pct"], int(result["is_abnormal"]), result["severity"], source,
        ),
    )
    reading_id = cur.lastrowid

    alert = None
    if result["is_abnormal"]:
        # UNIQUE(reading_id) means this can never duplicate for the same reading.
        acur = conn.execute(
            """INSERT OR IGNORE INTO alerts
               (machine_id, reading_id, actual_kwh, baseline_kwh, threshold_kwh,
                deviation_pct, severity, status, message)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?)""",
            (
                machine_id, reading_id, actual_kwh, result["baseline_kwh"], result["threshold_kwh"],
                result["deviation_pct"], result["severity"], result["reason"],
            ),
        )
        if acur.lastrowid:
            alert = conn.execute("SELECT * FROM alerts WHERE id = ?", (acur.lastrowid,)).fetchone()
            alert = dict(alert)

    conn.execute(
        "UPDATE machines SET current_kwh = ?, last_reading_at = datetime('now') WHERE id = ?",
        (actual_kwh, machine_id),
    )
    conn.commit()

    reading_row = dict(conn.execute("SELECT * FROM energy_readings WHERE id = ?", (reading_id,)).fetchone())
    conn.close()

    return {"reading": reading_row, "alert": alert, "evaluation": result}
