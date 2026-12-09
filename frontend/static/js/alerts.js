/* alerts.js — Alert Management: list, filter, acknowledge, resolve, explain */

let currentAlerts = [];

function alertRow(a) {
  return `
    <tr>
      <td>#${a.id}</td>
      <td><strong>${a.machine_name}</strong></td>
      <td>${fmtNum(a.actual_kwh)} kWh</td>
      <td>${fmtNum(a.baseline_kwh)} kWh</td>
      <td>${fmtNum(a.threshold_kwh)} kWh</td>
      <td style="color:${a.severity === 'critical' ? 'var(--crit)' : 'var(--warn)'}; font-weight:700;">${a.deviation_pct > 0 ? '+' : ''}${a.deviation_pct}%</td>
      <td>${severityBadge(a.severity)}</td>
      <td>${statusBadge(a.status)}</td>
      <td class="muted small">${timeAgo(a.created_at)}</td>
      <td style="white-space:nowrap;">
        <button class="btn btn-sm btn-ghost" data-explain="${a.id}" title="Why?"><i data-lucide="info"></i></button>
        ${a.status === 'open' ? `<button class="btn btn-sm btn-ghost" data-ack="${a.id}" title="Acknowledge"><i data-lucide="check"></i></button>` : ''}
        ${a.status !== 'resolved' ? `<button class="btn btn-sm btn-ghost" data-resolve="${a.id}" title="Resolve"><i data-lucide="check-check"></i></button>` : ''}
      </td>
    </tr>`;
}

async function loadAlerts() {
  const params = new URLSearchParams();
  const search = document.getElementById("searchInput").value.trim();
  const severity = document.getElementById("severityFilter").value;
  const status = document.getElementById("statusFilter").value;
  if (search) params.set("search", search);
  if (severity) params.set("severity", severity);
  if (status) params.set("status", status);

  try {
    const data = await API.get("/api/alerts?" + params.toString());
    currentAlerts = data.alerts;
    document.getElementById("alertCount").textContent = `${currentAlerts.length} alert(s)`;
    const body = document.getElementById("alertTableBody");
    body.innerHTML = currentAlerts.length
      ? currentAlerts.map(alertRow).join("")
      : `<tr><td colspan="10"><div class="empty-state"><i data-lucide="shield-check"></i><p>No alerts match your filters. All clear.</p></div></td></tr>`;
    lucide.createIcons();
    attachHandlers();
  } catch (e) {
    toast("Failed to load alerts: " + e.message, "error");
  }
}

function attachHandlers() {
  document.querySelectorAll("[data-explain]").forEach(b => b.addEventListener("click", () => explainAlert(b.dataset.explain)));
  document.querySelectorAll("[data-ack]").forEach(b => b.addEventListener("click", () => act(b.dataset.ack, "acknowledge")));
  document.querySelectorAll("[data-resolve]").forEach(b => b.addEventListener("click", () => act(b.dataset.resolve, "resolve")));
}

async function act(id, action) {
  try {
    await API.put(`/api/alerts/${id}/${action}`);
    toast(`Alert #${id} ${action}d.`, "success");
    loadAlerts();
  } catch (e) {
    toast(e.message, "error");
  }
}

const detailModal = document.getElementById("alertDetailModal");
document.getElementById("closeAlertDetailBtn").addEventListener("click", () => detailModal.classList.remove("open"));

function explainAlert(id) {
  const a = currentAlerts.find(x => String(x.id) === String(id));
  if (!a) return;
  document.getElementById("alertDetailBody").innerHTML = `
    <p>${severityBadge(a.severity)} ${statusBadge(a.status)}</p>
    <p style="line-height:1.6;">${a.message}</p>
    <div class="grid chart-grid-3" style="margin-top:12px;">
      <div class="card kpi-card"><div class="kpi-label">Actual</div><div class="kpi-value">${fmtNum(a.actual_kwh)}</div></div>
      <div class="card kpi-card"><div class="kpi-label">Baseline</div><div class="kpi-value">${fmtNum(a.baseline_kwh)}</div></div>
      <div class="card kpi-card"><div class="kpi-label">Threshold</div><div class="kpi-value">${fmtNum(a.threshold_kwh)}</div></div>
    </div>
    <p class="muted small" style="margin-top:12px;">Detected ${a.created_at} on ${a.machine_name} (${a.machine_category}).</p>
  `;
  detailModal.classList.add("open");
}

function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
document.getElementById("searchInput").addEventListener("input", debounce(loadAlerts, 300));
document.getElementById("severityFilter").addEventListener("change", loadAlerts);
document.getElementById("statusFilter").addEventListener("change", loadAlerts);

loadAlerts();
setInterval(loadAlerts, 12000);
