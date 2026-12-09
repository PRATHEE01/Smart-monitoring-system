/* reports.js — Report generation + CSV export */

async function loadMachineOptions() {
  const data = await API.get("/api/machines");
  const sel = document.getElementById("machineSelect");
  data.machines.forEach(m => {
    const opt = document.createElement("option");
    opt.value = m.id; opt.textContent = m.name;
    sel.appendChild(opt);
  });
}

function buildQuery() {
  const params = new URLSearchParams();
  params.set("type", document.getElementById("reportType").value);
  const machineId = document.getElementById("machineSelect").value;
  if (machineId) params.set("machine_id", machineId);
  const start = document.getElementById("startDate").value;
  const end = document.getElementById("endDate").value;
  if (start) params.set("start_date", start);
  if (end) params.set("end_date", end);
  return params;
}

function renderReport(r) {
  const breakdown = r.machine_breakdown.map(m => `
    <tr><td>${m.machine_name}</td><td>${fmtNum(m.total_kwh)}</td><td>${m.reading_count}</td>
    <td>${m.abnormal_count > 0 ? `<span style="color:var(--crit);font-weight:700;">${m.abnormal_count}</span>` : 0}</td></tr>
  `).join("") || `<tr><td colspan="4" class="muted">No data in this range.</td></tr>`;

  const recentReadings = r.readings.slice(-15).reverse().map(rd => `
    <tr><td class="muted small">${rd.recorded_at}</td><td>${fmtNum(rd.consumption_kwh)}</td><td>${fmtNum(rd.deviation_pct)}%</td><td>${severityBadge(rd.severity)}</td></tr>
  `).join("") || `<tr><td colspan="4" class="muted">No readings in this range.</td></tr>`;

  document.getElementById("reportOutput").innerHTML = `
    <div class="grid kpi-grid" style="grid-template-columns:repeat(4,1fr);margin-bottom:16px;">
      <div class="card kpi-card"><div class="kpi-label">Total Consumption</div><div class="kpi-value">${fmtNum(r.total_kwh)} kWh</div></div>
      <div class="card kpi-card"><div class="kpi-label">Average per Reading</div><div class="kpi-value">${fmtNum(r.average_kwh)} kWh</div></div>
      <div class="card kpi-card"><div class="kpi-label">Abnormal Events</div><div class="kpi-value">${r.abnormal_event_count}</div></div>
      <div class="card kpi-card"><div class="kpi-label">Estimated Cost</div><div class="kpi-value">${fmtINR(r.estimated_cost_inr)}</div></div>
    </div>
    <div class="card" style="margin-bottom:16px;">
      <div class="card-title-row"><h3>Machine-wise Breakdown</h3></div>
      <div class="table-wrap"><table><thead><tr><th>Machine</th><th>Total kWh</th><th>Readings</th><th>Abnormal</th></tr></thead>
      <tbody>${breakdown}</tbody></table></div>
    </div>
    <div class="card">
      <div class="card-title-row"><h3>Reading Log (most recent 15 of ${r.readings.length})</h3></div>
      <div class="table-wrap"><table><thead><tr><th>Timestamp</th><th>kWh</th><th>Deviation</th><th>Severity</th></tr></thead>
      <tbody>${recentReadings}</tbody></table></div>
    </div>
  `;
}

document.getElementById("generateBtn").addEventListener("click", async () => {
  try {
    const r = await API.get("/api/reports?" + buildQuery().toString());
    renderReport(r);
    toast("Report generated from live database records.", "success");
  } catch (e) { toast(e.message, "error"); }
});

document.getElementById("exportBtn").addEventListener("click", () => {
  window.location.href = "/api/reports/export?" + buildQuery().toString();
});

loadMachineOptions();
document.getElementById("generateBtn").click();
