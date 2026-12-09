/* analytics.js — Energy Analytics page */

let trendChart, abnormalChart;

function kpiCard(icon, label, value, sub) {
  return `<div class="card kpi-card"><div class="kpi-label"><i data-lucide="${icon}"></i> ${label}</div><div class="kpi-value">${value}</div><div class="kpi-sub">${sub}</div></div>`;
}

async function loadOverview() {
  const d = await API.get("/api/analytics/overview");
  document.getElementById("overviewKpis").innerHTML = [
    kpiCard("zap", "Total Energy (all time)", fmtNum(d.total_kwh_all_time) + " kWh", "every stored reading"),
    kpiCard("indian-rupee", "Estimated Cost (all time)", fmtINR(d.estimated_cost_inr_all_time), `@ ₹${d.tariff_inr_per_kwh}/kWh`),
    kpiCard("alert-triangle", "Abnormal Events (all time)", d.abnormal_events_total, "flagged by detection engine"),
    kpiCard("trending-up", "Peak Reading", d.peak_readings.length ? fmtNum(d.peak_readings[0].consumption_kwh) + " kWh" : "—", "single highest reading"),
  ].join("");
  document.getElementById("tariffInput").value = d.tariff_inr_per_kwh;
  lucide.createIcons();
}

async function loadTrend() {
  const period = document.getElementById("periodSelect").value;
  document.getElementById("periodLabel").textContent = period;
  const d = await API.get(`/api/analytics/trends?period=${period}`);
  const labels = d.trend.map(t => t.bucket);

  if (trendChart) trendChart.destroy();
  trendChart = new Chart(document.getElementById("trendChart"), {
    type: "line",
    data: { labels, datasets: [{ label: "kWh", data: d.trend.map(t => t.total_kwh), borderColor: "#3ea6ff", backgroundColor: "rgba(62,166,255,.12)", fill: true, tension: .3 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
  });

  if (abnormalChart) abnormalChart.destroy();
  abnormalChart = new Chart(document.getElementById("abnormalTrendChart"), {
    type: "bar",
    data: { labels, datasets: [{ label: "Abnormal events", data: d.trend.map(t => t.abnormal_count), backgroundColor: "#ff5d6c", borderRadius: 5, maxBarThickness: 30 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
  });
}

async function loadMachinePerf() {
  const tariff = parseFloat(document.getElementById("tariffInput").value) || 8.5;
  const d = await API.get("/api/analytics/machines");
  document.getElementById("machinePerfBody").innerHTML = d.machines.map(m => `
    <tr>
      <td><strong>${m.name}</strong></td>
      <td>${m.category}</td>
      <td>${fmtNum(m.baseline_kwh)}</td>
      <td>${fmtNum(m.total_kwh)}</td>
      <td>${fmtNum(m.avg_kwh)}</td>
      <td>${fmtNum(m.peak_kwh)}</td>
      <td>${m.abnormal_count > 0 ? `<span style="color:var(--crit);font-weight:700;">${m.abnormal_count}</span>` : '0'}</td>
      <td>${fmtINR(m.total_kwh * tariff)}</td>
    </tr>
  `).join("") || `<tr><td colspan="8" class="muted">No machine data yet.</td></tr>`;
}

document.getElementById("periodSelect").addEventListener("change", loadTrend);
document.getElementById("saveTariffBtn").addEventListener("click", async () => {
  const tariff = parseFloat(document.getElementById("tariffInput").value);
  if (isNaN(tariff) || tariff <= 0) { toast("Enter a valid tariff.", "error"); return; }
  try {
    await API.put("/api/settings", { tariff_inr_per_kwh: tariff });
    toast("Tariff updated.", "success");
    loadOverview();
    loadMachinePerf();
  } catch (e) { toast(e.message, "error"); }
});

loadOverview();
loadTrend();
loadMachinePerf();
