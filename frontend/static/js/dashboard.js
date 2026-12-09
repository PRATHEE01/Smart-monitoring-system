/* dashboard.js — Overview dashboard: KPIs + 5 charts, all from live DB data */

let charts = {};

function destroyChart(key) { if (charts[key]) { charts[key].destroy(); delete charts[key]; } }

const CHART_DEFAULTS = {
  color: "#93a1bd",
  gridColor: "rgba(255,255,255,0.05)",
};
Chart.defaults.color = CHART_DEFAULTS.color;
Chart.defaults.borderColor = CHART_DEFAULTS.gridColor;
Chart.defaults.font.family = "Inter, sans-serif";

function kpiCard(icon, label, value, sub) {
  return `
    <div class="card kpi-card">
      <div class="kpi-label"><i data-lucide="${icon}"></i> ${label}</div>
      <div class="kpi-value">${value}</div>
      <div class="kpi-sub">${sub}</div>
    </div>`;
}

function renderKPIs(d) {
  const grid = document.getElementById("kpiGrid");
  grid.innerHTML = [
    kpiCard("zap", "Total Energy (24h)", fmtNum(d.total_kwh_24h) + " kWh", "sum of all readings"),
    kpiCard("cpu", "Total Machines", d.total_machines, `${d.active_machines} active`),
    kpiCard("activity", "Active Machines", d.active_machines, `of ${d.total_machines} registered`),
    kpiCard("alert-triangle", "Abnormal Machines", d.abnormal_machines, `${d.open_alerts} open alerts`),
    kpiCard("gauge", "Avg Consumption (24h)", fmtNum(d.avg_kwh_24h) + " kWh", "per reading"),
    kpiCard("indian-rupee", "Estimated Cost (24h)", fmtINR(d.estimated_cost_inr_24h), `@ ₹${d.tariff_inr_per_kwh}/kWh`),
  ].join("");
  lucide.createIcons();
}

function renderHourlyChart(hourly) {
  destroyChart("hourly");
  const ctx = document.getElementById("hourlyChart");
  charts.hourly = new Chart(ctx, {
    type: "line",
    data: {
      labels: hourly.map(h => h.hour.slice(11, 16)),
      datasets: [{
        label: "kWh",
        data: hourly.map(h => h.total_kwh),
        borderColor: "#3ea6ff",
        backgroundColor: "rgba(62,166,255,0.12)",
        fill: true, tension: 0.35, pointRadius: 2,
      }],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true } } },
  });
}

function renderNormAbnChart(na) {
  destroyChart("normAbn");
  const ctx = document.getElementById("normAbnChart");
  charts.normAbn = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: ["Normal", "Abnormal"],
      datasets: [{ data: [na.normal_count || 0, na.abnormal_count || 0], backgroundColor: ["#2fd690", "#ff5d6c"], borderWidth: 0 }],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } }, cutout: "68%" },
  });
}

function renderDailyChart(daily) {
  destroyChart("daily");
  const ctx = document.getElementById("dailyChart");
  charts.daily = new Chart(ctx, {
    type: "bar",
    data: {
      labels: daily.map(d => d.day),
      datasets: [{ label: "kWh / day", data: daily.map(d => d.total_kwh), backgroundColor: "#22d3ee", borderRadius: 5, maxBarThickness: 34 }],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
  });
}

function renderMachineChart(mw) {
  destroyChart("machine");
  const ctx = document.getElementById("machineChart");
  charts.machine = new Chart(ctx, {
    type: "bar",
    data: {
      labels: mw.map(m => m.name),
      datasets: [{ label: "kWh (24h)", data: mw.map(m => m.total_kwh), backgroundColor: "#3ea6ff", borderRadius: 5, maxBarThickness: 34 }],
    },
    options: { responsive: true, maintainAspectRatio: false, indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true } } },
  });
}

function renderBaselineChart(bva) {
  destroyChart("baseline");
  const ctx = document.getElementById("baselineChart");
  charts.baseline = new Chart(ctx, {
    type: "bar",
    data: {
      labels: bva.map(b => b.machine),
      datasets: [
        { label: "Baseline kWh", data: bva.map(b => b.baseline_kwh), backgroundColor: "#5d6a88", borderRadius: 5, maxBarThickness: 28 },
        { label: "Actual kWh", data: bva.map(b => b.actual_kwh), backgroundColor: bva.map(b => b.actual_kwh > b.baseline_kwh * 1.3 ? "#ff5d6c" : "#2fd690"), borderRadius: 5, maxBarThickness: 28 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } }, scales: { y: { beginAtZero: true } } },
  });
}

async function loadDashboard() {
  try {
    const d = await API.get("/api/dashboard");
    renderKPIs(d.kpis);
    renderHourlyChart(d.charts.hourly);
    renderNormAbnChart(d.charts.normal_vs_abnormal);
    renderDailyChart(d.charts.daily);
    renderMachineChart(d.charts.machine_wise);
    renderBaselineChart(d.charts.baseline_vs_actual);
  } catch (e) {
    toast("Failed to load dashboard: " + e.message, "error");
  }
}

document.getElementById("refreshBtn").addEventListener("click", loadDashboard);
document.getElementById("rangeSelect").addEventListener("change", (e) => {
  document.getElementById("trendRangeLabel").textContent = `last ${e.target.value} days (hourly chart stays 24h)`;
});

loadDashboard();
setInterval(loadDashboard, 15000);
