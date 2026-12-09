-- Smart Energy Monitoring — Database Schema (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS machines (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    category        TEXT NOT NULL DEFAULT 'General',
    baseline_kwh    REAL NOT NULL CHECK (baseline_kwh > 0),
    threshold_pct   REAL NOT NULL DEFAULT 30,
    current_kwh     REAL NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'active',
    registered_at   TEXT NOT NULL DEFAULT (datetime('now')),
    last_reading_at TEXT
);

CREATE TABLE IF NOT EXISTS energy_readings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id      INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    consumption_kwh REAL NOT NULL,
    baseline_kwh    REAL NOT NULL,
    threshold_kwh   REAL NOT NULL,
    deviation_pct   REAL NOT NULL,
    is_abnormal     INTEGER NOT NULL DEFAULT 0,
    severity        TEXT NOT NULL DEFAULT 'normal',
    source          TEXT NOT NULL DEFAULT 'simulated',
    recorded_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_readings_machine ON energy_readings(machine_id);
CREATE INDEX IF NOT EXISTS idx_readings_time ON energy_readings(recorded_at);

CREATE TABLE IF NOT EXISTS alerts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id      INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    reading_id      INTEGER NOT NULL REFERENCES energy_readings(id) ON DELETE CASCADE,
    actual_kwh      REAL NOT NULL,
    baseline_kwh    REAL NOT NULL,
    threshold_kwh   REAL NOT NULL,
    deviation_pct   REAL NOT NULL,
    severity        TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'open',
    message         TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    acknowledged_at TEXT,
    resolved_at     TEXT,
    UNIQUE(reading_id)
);
CREATE INDEX IF NOT EXISTS idx_alerts_machine ON alerts(machine_id);
CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);

CREATE TABLE IF NOT EXISTS system_settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

INSERT OR IGNORE INTO system_settings (key, value) VALUES ('default_threshold_pct', '30');
INSERT OR IGNORE INTO system_settings (key, value) VALUES ('tariff_inr_per_kwh', '8.5');
INSERT OR IGNORE INTO system_settings (key, value) VALUES ('simulation_interval_sec', '5');
INSERT OR IGNORE INTO system_settings (key, value) VALUES ('simulation_running', '0');
INSERT OR IGNORE INTO system_settings (key, value) VALUES ('notifications_enabled', '1');
