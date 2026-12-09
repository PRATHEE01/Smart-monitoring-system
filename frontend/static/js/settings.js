/* settings.js — system settings + per-machine baseline/threshold editing */

async function loadSettings() {
  const s = await API.get("/api/settings");
  document.getElementById("sDefaultThreshold").value = s.default_threshold_pct;
  document.getElementById("sTariff").value = s.tariff_inr_per_kwh;
  document.getElementById("sInterval").value = s.simulation_interval_sec;
  document.getElementById("sNotif").value = s.notifications_enabled;
}

document.getElementById("saveSettingsBtn").addEventListener("click", async () => {
  try {
    await API.put("/api/settings", {
      default_threshold_pct: parseFloat(document.getElementById("sDefaultThreshold").value),
      tariff_inr_per_kwh: parseFloat(document.getElementById("sTariff").value),
      simulation_interval_sec: parseFloat(document.getElementById("sInterval").value),
      notifications_enabled: document.getElementById("sNotif").value,
    });
    toast("Settings saved.", "success");
  } catch (e) { toast(e.message, "error"); }
});

async function loadMachineSettings() {
  const data = await API.get("/api/machines");
  document.getElementById("machineSettingsBody").innerHTML = data.machines.map(m => `
    <tr data-row="${m.id}">
      <td><strong>${m.name}</strong></td>
      <td><input type="number" step="0.01" value="${m.baseline_kwh}" data-baseline style="width:100px;background:var(--bg-elevated);border:1px solid var(--border);color:var(--text);border-radius:6px;padding:6px 8px;"></td>
      <td><input type="number" step="1" value="${m.threshold_pct}" data-threshold style="width:80px;background:var(--bg-elevated);border:1px solid var(--border);color:var(--text);border-radius:6px;padding:6px 8px;"></td>
      <td><button class="btn btn-sm btn-primary" data-save="${m.id}">Save</button></td>
    </tr>
  `).join("");
  document.querySelectorAll("[data-save]").forEach(btn => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.save;
      const row = document.querySelector(`[data-row="${id}"]`);
      const baseline = parseFloat(row.querySelector("[data-baseline]").value);
      const threshold = parseFloat(row.querySelector("[data-threshold]").value);
      try {
        await API.put(`/api/machines/${id}`, { baseline_kwh: baseline, threshold_pct: threshold });
        toast("Machine thresholds updated.", "success");
      } catch (e) { toast(e.message, "error"); }
    });
  });
}

loadSettings();
loadMachineSettings();
