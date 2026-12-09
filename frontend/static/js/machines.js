/* machines.js — Machine Management: list, search, filter, CRUD, detail view */

let currentMachines = [];

function rowHTML(m) {
  const overBaseline = m.current_kwh > m.baseline_kwh * (1 + m.threshold_pct / 100);
  return `
    <tr>
      <td><strong>${m.name}</strong><div class="muted small">#${m.id}</div></td>
      <td>${m.category}</td>
      <td>${fmtNum(m.baseline_kwh)}</td>
      <td style="${overBaseline ? 'color:var(--crit);font-weight:700;' : ''}">${fmtNum(m.current_kwh)}</td>
      <td>${m.threshold_pct}%</td>
      <td>${statusBadge(m.status)}</td>
      <td class="muted small">${timeAgo(m.last_reading_at)}</td>
      <td style="white-space:nowrap;">
        <button class="btn btn-sm btn-ghost" data-view="${m.id}" title="View"><i data-lucide="eye"></i></button>
        <button class="btn btn-sm btn-ghost" data-edit="${m.id}" title="Edit"><i data-lucide="pencil"></i></button>
        <button class="btn btn-sm btn-ghost" data-del="${m.id}" title="Delete"><i data-lucide="trash-2"></i></button>
      </td>
    </tr>`;
}

async function loadMachines() {
  const search = document.getElementById("searchInput").value.trim();
  const status = document.getElementById("statusFilter").value;
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  try {
    const data = await API.get("/api/machines?" + params.toString());
    currentMachines = data.machines;
    const body = document.getElementById("machineTableBody");
    document.getElementById("machineCount").textContent = `${currentMachines.length} machine(s)`;
    if (!currentMachines.length) {
      body.innerHTML = `<tr><td colspan="8"><div class="empty-state"><i data-lucide="cpu"></i><p>No machines match your filters.</p></div></td></tr>`;
    } else {
      body.innerHTML = currentMachines.map(rowHTML).join("");
    }
    lucide.createIcons();
    attachRowHandlers();
  } catch (e) {
    toast("Failed to load machines: " + e.message, "error");
  }
}

function attachRowHandlers() {
  document.querySelectorAll("[data-view]").forEach(b => b.addEventListener("click", () => viewMachine(b.dataset.view)));
  document.querySelectorAll("[data-edit]").forEach(b => b.addEventListener("click", () => editMachine(b.dataset.edit)));
  document.querySelectorAll("[data-del]").forEach(b => b.addEventListener("click", () => deleteMachine(b.dataset.del)));
}

/* ---------- Add / Edit modal ---------- */
const modal = document.getElementById("machineModal");
function openModal(title) { document.getElementById("modalTitle").textContent = title; modal.classList.add("open"); }
function closeModal() { modal.classList.remove("open"); document.getElementById("machineForm").reset(); document.getElementById("machineId").value = ""; }

document.getElementById("addMachineBtn").addEventListener("click", () => openModal("Add Machine"));
document.getElementById("closeModalBtn").addEventListener("click", closeModal);
document.getElementById("cancelFormBtn").addEventListener("click", closeModal);

function editMachine(id) {
  const m = currentMachines.find(x => String(x.id) === String(id));
  if (!m) return;
  document.getElementById("machineId").value = m.id;
  document.getElementById("fName").value = m.name;
  document.getElementById("fCategory").value = m.category;
  document.getElementById("fStatus").value = m.status;
  document.getElementById("fBaseline").value = m.baseline_kwh;
  document.getElementById("fThreshold").value = m.threshold_pct;
  openModal("Edit Machine");
}

document.getElementById("machineForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("machineId").value;
  const payload = {
    name: document.getElementById("fName").value.trim(),
    category: document.getElementById("fCategory").value.trim(),
    status: document.getElementById("fStatus").value,
    baseline_kwh: parseFloat(document.getElementById("fBaseline").value),
    threshold_pct: parseFloat(document.getElementById("fThreshold").value),
  };
  try {
    if (id) {
      await API.put(`/api/machines/${id}`, payload);
      toast("Machine updated.", "success");
    } else {
      await API.post("/api/machines", payload);
      toast("Machine added.", "success");
    }
    closeModal();
    loadMachines();
  } catch (err) {
    toast(err.message, "error");
  }
});

async function deleteMachine(id) {
  const m = currentMachines.find(x => String(x.id) === String(id));
  if (!confirm(`Delete "${m ? m.name : 'this machine'}"? This also removes its readings and alerts.`)) return;
  try {
    await API.del(`/api/machines/${id}`);
    toast("Machine deleted.", "success");
    loadMachines();
  } catch (err) {
    toast(err.message, "error");
  }
}

/* ---------- Detail view ---------- */
const detailModal = document.getElementById("detailModal");
document.getElementById("closeDetailBtn").addEventListener("click", () => detailModal.classList.remove("open"));

async function viewMachine(id) {
  detailModal.classList.add("open");
  document.getElementById("detailBody").innerHTML = `<div class="loading-row">Loading…</div>`;
  try {
    const data = await API.get(`/api/machines/${id}`);
    const m = data.machine;
    document.getElementById("detailTitle").textContent = m.name;
    const recentReadings = data.readings.slice(0, 8).map(r => `
      <tr><td class="muted small">${r.recorded_at}</td><td>${fmtNum(r.consumption_kwh)}</td><td>${severityBadge(r.severity)}</td></tr>
    `).join("") || `<tr><td colspan="3" class="muted small">No readings yet.</td></tr>`;
    const recentAlerts = data.alerts.slice(0, 5).map(a => `
      <tr><td class="muted small">${a.created_at}</td><td>${severityBadge(a.severity)}</td><td>${statusBadge(a.status)}</td></tr>
    `).join("") || `<tr><td colspan="3" class="muted small">No alerts recorded.</td></tr>`;

    document.getElementById("detailBody").innerHTML = `
      <div class="grid chart-grid-even" style="margin-bottom:16px;">
        <div class="card kpi-card"><div class="kpi-label">Baseline</div><div class="kpi-value">${fmtNum(m.baseline_kwh)} kWh</div></div>
        <div class="card kpi-card"><div class="kpi-label">Current</div><div class="kpi-value">${fmtNum(m.current_kwh)} kWh</div></div>
      </div>
      <p class="muted small">Category: <strong>${m.category}</strong> · Threshold: <strong>${m.threshold_pct}%</strong> · Status: ${statusBadge(m.status)}</p>
      <h4 style="margin:16px 0 8px;font-size:13px;">Recent Readings</h4>
      <div class="table-wrap"><table><thead><tr><th>Time</th><th>kWh</th><th>Severity</th></tr></thead><tbody>${recentReadings}</tbody></table></div>
      <h4 style="margin:16px 0 8px;font-size:13px;">Recent Alerts</h4>
      <div class="table-wrap"><table><thead><tr><th>Time</th><th>Severity</th><th>Status</th></tr></thead><tbody>${recentAlerts}</tbody></table></div>
    `;
  } catch (e) {
    document.getElementById("detailBody").innerHTML = `<p class="muted">Failed to load machine: ${e.message}</p>`;
  }
}

document.getElementById("searchInput").addEventListener("input", debounce(loadMachines, 300));
document.getElementById("statusFilter").addEventListener("change", loadMachines);

function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

// Pre-fill search from ?search= query param (global search box on other pages)
const urlParams = new URLSearchParams(window.location.search);
if (urlParams.get("search")) document.getElementById("searchInput").value = urlParams.get("search");

loadMachines();
