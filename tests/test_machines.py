"""tests/test_machines.py — machine creation, update, deletion."""


def test_seeded_machines_present(client):
    resp = client.get("/api/machines")
    data = resp.get_json()
    assert resp.status_code == 200
    assert len(data["machines"]) == 5
    names = [m["name"] for m in data["machines"]]
    assert "CNC Machine" in names


def test_create_machine(client):
    resp = client.post("/api/machines", json={"name": "Test Lathe", "category": "Machining", "baseline_kwh": 3.5})
    assert resp.status_code == 201
    machine = resp.get_json()["machine"]
    assert machine["name"] == "Test Lathe"
    assert machine["baseline_kwh"] == 3.5
    assert machine["threshold_pct"] == 30


def test_create_machine_rejects_invalid_baseline(client):
    resp = client.post("/api/machines", json={"name": "Bad Machine", "baseline_kwh": -5})
    assert resp.status_code == 400


def test_update_machine(client):
    created = client.post("/api/machines", json={"name": "Updatable", "baseline_kwh": 2.0}).get_json()["machine"]
    resp = client.put(f"/api/machines/{created['id']}", json={"baseline_kwh": 4.0, "threshold_pct": 20})
    assert resp.status_code == 200
    updated = resp.get_json()["machine"]
    assert updated["baseline_kwh"] == 4.0
    assert updated["threshold_pct"] == 20


def test_delete_machine(client):
    created = client.post("/api/machines", json={"name": "Deletable", "baseline_kwh": 1.0}).get_json()["machine"]
    resp = client.delete(f"/api/machines/{created['id']}")
    assert resp.status_code == 200
    follow_up = client.get(f"/api/machines/{created['id']}")
    assert follow_up.status_code == 404


def test_delete_nonexistent_machine_404(client):
    resp = client.delete("/api/machines/999999")
    assert resp.status_code == 404
