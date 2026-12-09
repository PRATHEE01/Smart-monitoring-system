"""tests/test_alerts.py — alert generation, acknowledge, resolve."""


def _make_abnormal_alert(client):
    machines = client.get("/api/machines").get_json()["machines"]
    machine = machines[0]
    resp = client.post("/api/energy/readings", json={
        "machine_id": machine["id"],
        "consumption_kwh": machine["baseline_kwh"] * 2,
    })
    return resp.get_json()


def test_abnormal_reading_creates_alert(client):
    data = _make_abnormal_alert(client)
    assert data["alert"] is not None
    assert data["alert"]["status"] == "open"


def test_normal_reading_creates_no_alert(client):
    machines = client.get("/api/machines").get_json()["machines"]
    machine = machines[0]
    resp = client.post("/api/energy/readings", json={
        "machine_id": machine["id"],
        "consumption_kwh": machine["baseline_kwh"],
    })
    assert resp.get_json()["alert"] is None


def test_acknowledge_alert(client):
    data = _make_abnormal_alert(client)
    alert_id = data["alert"]["id"]
    resp = client.put(f"/api/alerts/{alert_id}/acknowledge")
    assert resp.status_code == 200
    assert resp.get_json()["alert"]["status"] == "acknowledged"


def test_resolve_alert(client):
    data = _make_abnormal_alert(client)
    alert_id = data["alert"]["id"]
    resp = client.put(f"/api/alerts/{alert_id}/resolve")
    assert resp.status_code == 200
    assert resp.get_json()["alert"]["status"] == "resolved"


def test_filter_alerts_by_severity(client):
    _make_abnormal_alert(client)
    resp = client.get("/api/alerts?severity=critical")
    data = resp.get_json()
    assert all(a["severity"] == "critical" for a in data["alerts"])


def test_acknowledge_nonexistent_alert_404(client):
    resp = client.put("/api/alerts/999999/acknowledge")
    assert resp.status_code == 404
