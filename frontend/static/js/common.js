/* common.js — shared across every page: sidebar, topbar, toasts, notifications */

const API = {
  get: (url) => fetch(url).then(handleResp),
  post: (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) }).then(handleResp),
  put: (url, body) => fetch(url, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) }).then(handleResp),
  del: (url) => fetch(url, { method: "DELETE" }).then(handleResp),
};

async function handleResp(resp) {
  let data;
  try { data = await resp.json(); } catch (e) { data = {}; }
  if (!resp.ok) {
    const msg = data.error || `Request failed (${resp.status})`;
    throw new Error(msg);
  }
  return data;
}

function toast(message, type = "info") {
  const host = document.getElementById("toastHost");
  if (!host) return;
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  host.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function fmtNum(n, digits = 2) {
  if (n === null || n === undefined || isNaN(n)) return "0";
  return Number(n).toLocaleString("en-IN", { maximumFractionDigits: digits });
}

function fmtINR(n) {
  return "₹" + fmtNum(n, 2);
}

function timeAgo(iso) {
  if (!iso) return "—";
  const d = new Date(iso.replace(" ", "T") + "Z");
  const diff = Math.floor((Date.now() - d.getTime()) / 1000);
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

function severityBadge(sev) {
  return `<span class="badge badge-${sev}">${sev}</span>`;
}
function statusBadge(st) {
  return `<span class="badge badge-${st}">${st}</span>`;
}

/* ---------- Sidebar collapse ---------- */
(function initSidebar() {
  const sidebar = document.getElementById("sidebar");
  const toggle = document.getElementById("sidebarToggle");
  const mobileToggle = document.getElementById("mobileNavToggle");
  if (!sidebar) return;
  if (localStorage.getItem("sem_sidebar_collapsed") === "1") sidebar.classList.add("collapsed");
  toggle && toggle.addEventListener("click", () => {
    sidebar.classList.toggle("collapsed");
    localStorage.setItem("sem_sidebar_collapsed", sidebar.classList.contains("collapsed") ? "1" : "0");
  });
  mobileToggle && mobileToggle.addEventListener("click", () => sidebar.classList.toggle("mobile-open"));
})();

/* ---------- Notifications panel ---------- */
(function initNotifications() {
  const btn = document.getElementById("notifBtn");
  const panel = document.getElementById("notifPanel");
  const list = document.getElementById("notifList");
  const dot = document.getElementById("notifDot");
  if (!btn) return;

  btn.addEventListener("click", () => panel.classList.toggle("open"));
  document.addEventListener("click", (e) => {
    if (!panel.contains(e.target) && !btn.contains(e.target)) panel.classList.remove("open");
  });

  async function loadNotifs() {
    try {
      const data = await API.get("/api/alerts?status=open");
      const alerts = data.alerts || [];
      dot.style.display = alerts.length ? "block" : "none";
      if (!alerts.length) {
        list.innerHTML = `<p class="muted small" style="padding:14px;">No open alerts. All machines within threshold.</p>`;
        return;
      }
      list.innerHTML = alerts.slice(0, 8).map(a => `
        <div class="notif-item">
          <i data-lucide="${a.severity === 'critical' ? 'alert-octagon' : 'alert-triangle'}" style="color:${a.severity === 'critical' ? 'var(--crit)' : 'var(--warn)'}"></i>
          <div>
            <div><strong>${a.machine_name}</strong> — ${a.severity}</div>
            <div class="muted small">${a.deviation_pct > 0 ? '+' : ''}${a.deviation_pct}% deviation · ${timeAgo(a.created_at)}</div>
          </div>
        </div>`).join("");
      lucide.createIcons();
    } catch (e) { /* silent */ }
  }
  loadNotifs();
  setInterval(loadNotifs, 8000);
})();

/* ---------- Simulation status pill (every page) ---------- */
async function refreshSimPill() {
  const pill = document.getElementById("simPill");
  if (!pill) return;
  try {
    const data = await API.get("/api/simulation/status");
    pill.className = "sim-pill " + (data.running ? "running" : "paused");
    pill.innerHTML = `<i data-lucide="circle"></i> Simulation ${data.running ? "Running" : "Paused"}`;
    lucide.createIcons();
  } catch (e) {
    pill.textContent = "Simulation status unavailable";
  }
}
refreshSimPill();
setInterval(refreshSimPill, 10000);

/* ---------- Global search (very simple client-side router) ---------- */
(function initSearch() {
  const input = document.getElementById("globalSearch");
  if (!input) return;
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && input.value.trim()) {
      window.location.href = `/machines?search=${encodeURIComponent(input.value.trim())}`;
    }
  });
})();
