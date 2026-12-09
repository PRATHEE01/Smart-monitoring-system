/* api_docs.js — static documentation of every real endpoint this backend implements */

const ENDPOINTS = [
  { method: "GET", path: "/api/dashboard", desc: "Overview KPIs + chart data",
    params: "none", body: "—",
    response: `{ "kpis": {...}, "charts": { "hourly": [...], "daily": [...], "machine_wise": [...], "normal_vs_abnormal": {...}, "baseline_vs_actual": [...] } }` },
  { method: "GET", path: "/api/machines", desc: "List machines (search, status filters)",
    params: "?search=&status=", body: "—", response: `{ "machines": [ { "id":1, "name":"CNC Machine", "baseline_kwh":5.0, ... } ] }` },
  { method: "POST", path: "/api/machines", desc: "Create a machine",
    params: "none", body: `{ "name":"CNC #2", "category":"Machining", "baseline_kwh":5.0, "threshold_pct":30 }`,
    response: `{ "machine": {...} }  — 201 Created` },
  { method: "GET", path: "/api/machines/<id>", desc: "Machine details + recent readings/alerts",
    params: "path: id", body: "—", response: `{ "machine": {...}, "readings":[...], "alerts":[...] }` },
  { method: "PUT", path: "/api/machines/<id>", desc: "Update a machine",
    params: "path: id", body: `{ "baseline_kwh":5.5, "threshold_pct":25 }`, response: `{ "machine": {...} }` },
  { method: "DELETE", path: "/api/machines/<id>", desc: "Delete a machine (cascades readings & alerts)",
    params: "path: id", body: "—", response: `{ "deleted": 1 }` },
  { method: "GET", path: "/api/energy/readings", desc: "List energy readings",
    params: "?machine_id=&limit=", body: "—", response: `{ "readings": [...] }` },
  { method: "POST", path: "/api/energy/readings", desc: "Submit a manual reading (runs full detection pipeline)",
    params: "none", body: `{ "machine_id":1, "consumption_kwh":9.0 }`,
    response: `{ "reading": {...}, "alert": {...}|null, "evaluation": {...} }  — 201 Created` },
  { method: "GET", path: "/api/energy/trends", desc: "Daily consumption trend",
    params: "?days=7&machine_id=", body: "—", response: `{ "trend": [ { "day":"2026-11-01", "total_kwh":62.1, ... } ] }` },
  { method: "POST", path: "/api/simulation/start", desc: "Start the background simulated-data engine",
    params: "none", body: "—", response: `{ "status": "started" }` },
  { method: "POST", path: "/api/simulation/pause", desc: "Pause the simulation engine",
    params: "none", body: "—", response: `{ "status": "paused" }` },
  { method: "GET", path: "/api/simulation/status", desc: "Current simulation run state",
    params: "none", body: "—", response: `{ "running": true, "interval_sec": 5 }` },
  { method: "POST", path: "/api/simulation/demo", desc: "Judge Demonstration Mode — forces a controlled abnormal reading",
    params: "none", body: `{ "machine_id": 1 }  (optional)`, response: `{ "machine": {...}, "result": {...}, "narrative": [...] }` },
  { method: "POST", path: "/api/detection/check", desc: "Run the detection formula against arbitrary numbers (no DB write)",
    params: "none", body: `{ "baseline_kwh":5, "actual_kwh":9, "threshold_pct":30 }`,
    response: `{ "deviation_pct":80.0, "severity":"critical", "is_abnormal":true, "reason":"..." }` },
  { method: "GET", path: "/api/detection/history", desc: "All readings flagged abnormal",
    params: "?machine_id=", body: "—", response: `{ "history": [...] }` },
  { method: "GET", path: "/api/alerts", desc: "List alerts (filterable)",
    params: "?severity=&status=&machine_id=&search=", body: "—", response: `{ "alerts": [...] }` },
  { method: "PUT", path: "/api/alerts/<id>/acknowledge", desc: "Mark alert acknowledged",
    params: "path: id", body: "—", response: `{ "alert": {...} }` },
  { method: "PUT", path: "/api/alerts/<id>/resolve", desc: "Mark alert resolved",
    params: "path: id", body: "—", response: `{ "alert": {...} }` },
  { method: "GET", path: "/api/analytics/overview", desc: "All-time totals, cost, peak readings",
    params: "none", body: "—", response: `{ "total_kwh_all_time":..., "estimated_cost_inr_all_time":..., "peak_readings":[...] }` },
  { method: "GET", path: "/api/analytics/machines", desc: "Per-machine performance comparison",
    params: "none", body: "—", response: `{ "machines": [ { "name":"CNC Machine", "total_kwh":..., "peak_kwh":..., "abnormal_count":... } ] }` },
  { method: "GET", path: "/api/analytics/trends", desc: "Daily / weekly / monthly bucketed trend",
    params: "?period=daily|weekly|monthly", body: "—", response: `{ "period":"weekly", "trend":[...] }` },
  { method: "GET", path: "/api/reports", desc: "Generate a report (daily/weekly/monthly/machine/abnormal)",
    params: "?type=&machine_id=&start_date=&end_date=", body: "—", response: `{ "total_kwh":..., "machine_breakdown":[...], "readings":[...] }` },
  { method: "GET", path: "/api/reports/export", desc: "Same report, returned as a downloadable CSV file",
    params: "?type=&machine_id=&start_date=&end_date=", body: "—", response: `text/csv file download` },
  { method: "GET", path: "/api/settings", desc: "Get all system settings",
    params: "none", body: "—", response: `{ "default_threshold_pct":"30", "tariff_inr_per_kwh":"8.5", ... }` },
  { method: "PUT", path: "/api/settings", desc: "Update one or more settings",
    params: "none", body: `{ "tariff_inr_per_kwh": 9.2 }`, response: `{ ...updated settings... }` },
  { method: "GET", path: "/api/source/tree", desc: "Full project file tree (for the Source Code Explorer)",
    params: "none", body: "—", response: `{ "type":"folder", "name":"smart-energy-monitoring", "children":[...] }` },
  { method: "GET", path: "/api/source/file", desc: "Raw contents of one project source file",
    params: "?path=backend/detection_engine.py", body: "—", response: `{ "path":"...", "content":"..." }` },
  { method: "GET", path: "/api/project/export", desc: "Download the entire project as a ZIP",
    params: "none", body: "—", response: `application/zip file download` },
];

function render() {
  const host = document.getElementById("endpointList");
  host.innerHTML = ENDPOINTS.map((e, i) => `
    <div class="endpoint" id="ep-${i}">
      <div class="endpoint-head" data-toggle="${i}">
        <span class="method-tag method-${e.method}">${e.method}</span>
        <span class="endpoint-path">${e.path}</span>
        <span class="endpoint-desc">${e.desc}</span>
        <i data-lucide="chevron-down" style="width:16px;height:16px;color:var(--text-faint);"></i>
      </div>
      <div class="endpoint-body">
        <h4>Query / Path Parameters</h4>
        <pre>${e.params}</pre>
        <h4>Example Request Body</h4>
        <pre>${e.body}</pre>
        <h4>Example Response</h4>
        <pre>${e.response}</pre>
        <h4>Status Codes</h4>
        <pre>200 OK · 201 Created (on POST that creates a record) · 400 Bad Request (validation) · 404 Not Found · 415 Unsupported file type (source explorer only)</pre>
      </div>
    </div>
  `).join("");
  lucide.createIcons();
  document.querySelectorAll("[data-toggle]").forEach(h => {
    h.addEventListener("click", () => document.getElementById(`ep-${h.dataset.toggle}`).classList.toggle("open"));
  });
}
render();
