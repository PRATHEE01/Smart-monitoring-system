# Smart Energy Monitoring
**Intelligent Industrial Energy Analytics and Abnormal Usage Detection System**

A full-stack industrial energy monitoring platform: Python/Flask backend, SQLite
database, server-rendered HTML/CSS/JS frontend, Chart.js visualizations, and a
rule-based, explainable abnormal-energy detection engine.

> **This is a working application, not a static mock-up.** Every chart, table
> and KPI is computed from real SQLite records; every button is wired to a
> real Flask API endpoint; the detection engine runs real Python math.

---

## 1. Requirements

- Python 3.9+
- pip

## 2. Install dependencies

```bash
cd smart-energy-monitoring
pip install -r requirements.txt
```

## 3. Initialize the database

The database auto-initializes (schema + 5 starter machines) the first time
you run the app. To do it explicitly instead:

```bash
python -c "from database.db import init_db; init_db(seed=True)"
```

This creates `database/energy_monitor.db`.

## 4. Start the Flask server

```bash
python app.py
```

## 5. Open the application

Visit **http://127.0.0.1:5000** in your browser.

## 6. Run the automated tests

```bash
pip install pytest   # if not already installed
pytest -v
```

---

## Project structure

```
smart-energy-monitoring/
├── app.py                     Flask app factory, page routes, blueprint registration
├── config.py                  App configuration
├── requirements.txt
├── README.md
├── database/
│   ├── db.py                  Connection helper + init_db()
│   ├── schema.sql              Table definitions + default settings
│   └── energy_monitor.db       Created on first run (SQLite file)
├── backend/
│   ├── detection_engine.py     The core rule-based abnormal-usage algorithm
│   ├── machine_routes.py       /api/machines  (CRUD)
│   ├── energy_routes.py        /api/energy/*, /api/simulation/*, /api/detection/*
│   ├── alert_routes.py         /api/alerts/*
│   ├── analytics_routes.py     /api/dashboard, /api/analytics/*
│   ├── report_routes.py        /api/reports, /api/reports/export (CSV)
│   ├── settings_routes.py      /api/settings
│   └── code_explorer_routes.py /api/source/*, /api/project/export (ZIP)
├── frontend/
│   ├── templates/               Jinja2 page templates (dashboard, machines, …)
│   └── static/
│       ├── css/style.css        Dark navy / electric-blue industrial theme
│       └── js/                  One JS file per page + common.js
└── tests/
    ├── conftest.py              Isolated temp-SQLite pytest fixtures
    ├── test_machines.py
    ├── test_detection.py
    └── test_alerts.py
```

## How the detection engine works

```
threshold_kwh = baseline_kwh * (1 + threshold_pct / 100)
deviation_pct = (actual_kwh - baseline_kwh) / baseline_kwh * 100
```

| Reading (baseline 5 kWh, threshold 30%) | Threshold | Result |
|---|---|---|
| 4.8 kWh | 6.5 kWh | Normal |
| 5.5 kWh | 6.5 kWh | Normal |
| 6.5 kWh | 6.5 kWh | Normal (must *exceed*, not just reach) |
| 9.0 kWh | 6.5 kWh | **Abnormal — critical, +80% deviation** |

Severity above the threshold is `warning` up to 2× the threshold percentage,
and `critical` beyond that. Every flagged reading stores a plain-English
explanation alongside the numbers (see `backend/detection_engine.py`).

Detection runs **in Python on the backend** (`process_reading()`), for every
reading regardless of source (simulated engine, manual entry, or the judge
demo), and is idempotent per reading via a `UNIQUE(reading_id)` constraint on
the `alerts` table — one reading can never generate two alerts.

## Simulated data

This prototype does not connect to physical sensors. A background thread
(`backend/energy_routes.py :: _simulation_loop`) generates a random-walk
reading per machine on a configurable interval, with a small chance of a mild
or abnormal excursion, and feeds every reading through the real detection
pipeline. This is clearly labelled in the UI
(**SIMULATED DATA — NO PHYSICAL SENSOR CONNECTION**) on the Simulation page.

## Judge Demonstration Mode

`POST /api/simulation/demo` forces a chosen machine's reading to ~1.8× its
baseline (e.g. 5 → 9 kWh/hour), runs it through the same detection pipeline,
and returns a step-by-step narrative. The Simulation page's
**"Run Live Demo Scenario"** button drives this end-to-end, including storing
the reading/alert and updating the dashboard.

## Notes & honesty

- No financial or energy "savings" are claimed anywhere — only measured
  consumption and its cost at the configured tariff.
- The report/CSV export and every chart query SQLite directly at request
  time; nothing is cached as static numbers.
- Authentication was out of scope for this build and was not implemented;
  there is no login page. If you need auth, add a `users` table (a
  placeholder is documented in `database/schema.sql`'s comments) and wrap the
  page routes in `app.py` with a login-required decorator.
