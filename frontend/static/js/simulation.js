/* simulation.js — simulation start/pause, manual reading entry, judge demo mode */

async function refreshLocalSimPill() {
  const pill = document.getElementById("simPill2");
  try {
    const data = await API.get("/api/simulation/status");
    pill.className = "sim-pill " + (data.running ? "running" : "paused");
    pill.innerHTML = `<i data-lucide="circle"></i> ${data.running ? "Running" : "Paused"} (every ${data.interval_sec}s)`;
    lucide.createIcons();
  } catch (e) { pill.textContent = "Unavailable"; }
}

document.getElementById("startBtn").addEventListener("click", async () => {
  const interval = parseFloat(document.getElementById("intervalInput").value) || 5;
  try {
    await API.put("/api/settings", { simulation_interval_sec: interval });
    await API.post("/api/simulation/start");
    toast("Simulation started.", "success");
    refreshLocalSimPill();
  } catch (e) { toast(e.message, "error"); }
});

document.getElementById("pauseBtn").addEventListener("click", async () => {
  try {
    await API.post("/api/simulation/pause");
    toast("Simulation paused.", "success");
    refreshLocalSimPill();
  } catch (e) { toast(e.message, "error"); }
});

async function loadMachinesIntoSelects() {
  const data = await API.get("/api/machines");
  const manualSel = document.getElementById("manualMachine");
  const demoSel = document.getElementById("demoMachine");
  data.machines.forEach(m => {
    const opt1 = document.createElement("option"); opt1.value = m.id; opt1.textContent = `${m.name} (baseline ${m.baseline_kwh} kWh)`;
    manualSel.appendChild(opt1);
    const opt2 = document.createElement("option"); opt2.value = m.id; opt2.textContent = `${m.name} (baseline ${m.baseline_kwh} kWh)`;
    demoSel.appendChild(opt2);
  });
}

document.getElementById("submitManualBtn").addEventListener("click", async () => {
  const machineId = document.getElementById("manualMachine").value;
  const reading = parseFloat(document.getElementById("manualReading").value);
  if (!machineId || isNaN(reading)) { toast("Choose a machine and enter a reading.", "error"); return; }
  try {
    const r = await API.post("/api/energy/readings", { machine_id: parseInt(machineId), consumption_kwh: reading });
    const ev = r.evaluation;
    document.getElementById("manualResult").innerHTML = `
      <div class="card" style="background:var(--bg-elevated);">
        <p>${severityBadge(ev.severity)} Deviation <strong>${ev.deviation_pct > 0 ? '+' : ''}${ev.deviation_pct}%</strong></p>
        <p class="muted small">${ev.reason}</p>
      </div>`;
    toast(ev.is_abnormal ? "Reading stored — alert generated." : "Reading stored — within normal range.", ev.is_abnormal ? "warning" : "success");
  } catch (e) { toast(e.message, "error"); }
});

document.getElementById("runDemoBtn").addEventListener("click", async () => {
  const machineId = document.getElementById("demoMachine").value;
  const btn = document.getElementById("runDemoBtn");
  btn.disabled = true; btn.innerHTML = `<i data-lucide="loader"></i> Running…`; lucide.createIcons();
  try {
    const payload = machineId ? { machine_id: parseInt(machineId) } : {};
    const r = await API.post("/api/simulation/demo", payload);
    renderDemoOutput(r);
    toast("Demo scenario complete — check Alerts and Analytics.", "success");
  } catch (e) {
    toast(e.message, "error");
  } finally {
    btn.disabled = false; btn.innerHTML = `<i data-lucide="zap"></i> Run Live Demo Scenario`; lucide.createIcons();
  }
});

document.getElementById("resetDemoBtn").addEventListener("click", () => {
  document.getElementById("demoOutput").innerHTML = "";
});

function renderDemoOutput(r) {
  const ev = r.result.evaluation;
  const steps = r.narrative.map((s, i) => `
    <div style="display:flex;gap:12px;padding:10px 0;border-bottom:1px solid var(--border);">
      <div style="width:22px;height:22px;border-radius:50%;background:var(--surface-2);display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:var(--accent-2);flex-shrink:0;">${i + 1}</div>
      <div>${s}</div>
    </div>`).join("");

  document.getElementById("demoOutput").innerHTML = `
    <div class="grid chart-grid-3" style="margin-bottom:16px;">
      <div class="card kpi-card"><div class="kpi-label">Baseline</div><div class="kpi-value">${fmtNum(r.machine.baseline_kwh)} kWh</div></div>
      <div class="card kpi-card"><div class="kpi-label">Demo Reading</div><div class="kpi-value" style="color:var(--crit);">${fmtNum(ev.actual_kwh)} kWh</div></div>
      <div class="card kpi-card"><div class="kpi-label">Deviation</div><div class="kpi-value">${ev.deviation_pct > 0 ? '+' : ''}${ev.deviation_pct}%</div></div>
    </div>
    <div class="card" style="margin-bottom:16px;">${steps}</div>
    <div class="card" style="background:var(--bg-elevated);">
      <p>${severityBadge(ev.severity)} <strong style="margin-left:6px;">${ev.severity === 'critical' ? 'ABNORMAL ENERGY USAGE DETECTED' : ev.is_abnormal ? 'Abnormal usage flagged' : 'No abnormality'}</strong></p>
      <p class="muted small">${ev.reason}</p>
    </div>
  `;
}

loadMachinesIntoSelects();
refreshLocalSimPill();
setInterval(refreshLocalSimPill, 6000);
