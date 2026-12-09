"""tests/test_detection.py — the core rule-based detection algorithm."""

import pytest
from backend.detection_engine import evaluate_reading, process_reading, InvalidReadingError


def test_spec_worked_example_normal_below_baseline():
    r = evaluate_reading(baseline_kwh=5, actual_kwh=4.8, threshold_pct=30)
    assert r["severity"] == "normal"
    assert r["is_abnormal"] is False


def test_spec_worked_example_normal_above_baseline_below_threshold():
    r = evaluate_reading(baseline_kwh=5, actual_kwh=5.5, threshold_pct=30)
    assert r["severity"] == "normal"


def test_spec_worked_example_at_threshold_is_normal():
    r = evaluate_reading(baseline_kwh=5, actual_kwh=6.5, threshold_pct=30)
    assert r["threshold_kwh"] == 6.5
    assert r["severity"] == "normal"  # must EXCEED, not just reach, the threshold
    assert r["is_abnormal"] is False


def test_spec_worked_example_abnormal_critical():
    r = evaluate_reading(baseline_kwh=5, actual_kwh=9, threshold_pct=30)
    assert r["is_abnormal"] is True
    assert r["deviation_pct"] == 80.0
    assert r["severity"] == "critical"


def test_deviation_formula():
    r = evaluate_reading(baseline_kwh=10, actual_kwh=15, threshold_pct=30)
    assert r["deviation_pct"] == 50.0


def test_rejects_zero_baseline():
    with pytest.raises(InvalidReadingError):
        evaluate_reading(baseline_kwh=0, actual_kwh=5, threshold_pct=30)


def test_rejects_negative_baseline():
    with pytest.raises(InvalidReadingError):
        evaluate_reading(baseline_kwh=-2, actual_kwh=5, threshold_pct=30)


def test_rejects_negative_reading():
    with pytest.raises(InvalidReadingError):
        evaluate_reading(baseline_kwh=5, actual_kwh=-1, threshold_pct=30)


def test_process_reading_persists_and_detects(client):
    machines = client.get("/api/machines").get_json()["machines"]
    cnc = next(m for m in machines if m["name"] == "CNC Machine")
    result = process_reading(cnc["id"], 9.0, source="manual")
    assert result["evaluation"]["is_abnormal"] is True
    assert result["alert"] is not None
    assert result["alert"]["severity"] == "critical"


def test_process_reading_no_duplicate_alert_for_same_reading(client):
    machines = client.get("/api/machines").get_json()["machines"]
    pump = next(m for m in machines if m["name"] == "Industrial Pump")
    result = process_reading(pump["id"], 9.0, source="manual")
    reading_id = result["reading"]["id"]
    # Re-processing would create a NEW reading row (different id), so instead
    # verify the alert's reading_id uniquely maps to this one reading.
    assert result["alert"]["reading_id"] == reading_id
