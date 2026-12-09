"""
database/db.py
Central SQLite connection + initialization helper for the
Smart Energy Monitoring system.
"""

import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "energy_monitor.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")


def get_connection():
    """Return a new SQLite connection with row access by column name
    and foreign keys enforced."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(seed=True):
    """Create tables from schema.sql if they do not already exist, and
    optionally seed the machines table with starter data."""
    conn = get_connection()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()

    if seed:
        cur = conn.execute("SELECT COUNT(*) AS c FROM machines")
        if cur.fetchone()["c"] == 0:
            seed_machines(conn)
    conn.close()


def seed_machines(conn):
    """Insert the starter fleet of example machines."""
    starter_machines = [
        ("CNC Machine", "Machining", 5.0, 30),
        ("Industrial Compressor", "Pneumatics", 7.2, 30),
        ("Conveyor Belt", "Material Handling", 2.8, 30),
        ("Hydraulic Press", "Forming", 9.5, 30),
        ("Industrial Pump", "Fluid Systems", 4.1, 30),
    ]
    conn.executemany(
        """INSERT INTO machines (name, category, baseline_kwh, threshold_pct, current_kwh, status)
           VALUES (?, ?, ?, ?, ?, 'active')""",
        [(n, c, b, t, b) for (n, c, b, t) in starter_machines],
    )
    conn.commit()


def query_all(sql, params=()):
    conn = get_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def query_one(sql, params=()):
    conn = get_connection()
    row = conn.execute(sql, params).fetchone()
    conn.close()
    return dict(row) if row else None


def execute(sql, params=()):
    """Run an INSERT/UPDATE/DELETE and return (lastrowid, rowcount)."""
    conn = get_connection()
    cur = conn.execute(sql, params)
    conn.commit()
    last_id, row_count = cur.lastrowid, cur.rowcount
    conn.close()
    return last_id, row_count
