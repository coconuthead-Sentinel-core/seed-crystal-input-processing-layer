"""End-to-end FastAPI tests."""

from fastapi.testclient import TestClient
from seed_crystal.app import app


client = TestClient(app)


def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert "endpoints" in r.json()


def test_master_grid_contract():
    r = client.get("/master-grid/contract")
    assert r.status_code == 200
    contract = r.json()["contract"]
    assert len(contract) == 7
    assert "L1_BASELINE" in contract
    assert "L7_RESPONSE" in contract


def test_post_event_runs_full_pipeline():
    payload = {
        "title": "test event",
        "channel": "http",
        "payload": {"key": "value"},
    }
    r = client.post("/input/event", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["outcome"] == "acknowledged"
    assert body["lifecycle_stage"] == "ACKNOWLEDGED"
    assert len(body["layer_trace"]) >= 7


def test_post_glyph_parses_and_dispatches():
    r = client.post("/input/glyph", json={"expression": "📥 → ⚙️ → 📤"})
    assert r.status_code == 200
    body = r.json()
    assert body["outcome"] == "acknowledged"
    assert body["validation"]["facts"]["payload_keys"] == ["expression", "function_form"]


def test_post_glyph_returns_422_on_parse_error():
    r = client.post("/input/glyph", json={"expression": "📥 → (⚙️"})
    assert r.status_code == 422
    assert "parse error" in r.json()["detail"].lower()


def test_lifecycle_inspection_flow():
    # First create
    create_resp = client.post("/input/event", json={"title": "inspect me", "channel": "http"})
    doc_id = create_resp.json()["doc_id"]

    # Then inspect
    lc_resp = client.get(f"/input/lifecycle/{doc_id}")
    assert lc_resp.status_code == 200
    assert lc_resp.json()["stage"] == "ACKNOWLEDGED"
    # Should show all 4 stages in history
    history_stages = [h["stage"] for h in lc_resp.json()["history"]]
    assert history_stages == ["RECEIVED", "CLASSIFIED", "DISPATCHED", "ACKNOWLEDGED"]


def test_audit_endpoint_returns_entries():
    client.post("/input/event", json={"title": "audit me", "channel": "http"})
    r = client.get("/input/audit")
    assert r.status_code == 200
    assert r.json()["count"] >= 1


def test_lifecycle_404_for_unknown_doc_id():
    r = client.get("/input/lifecycle/INP-MISSING-999")
    assert r.status_code == 404


def test_openapi_schema_available():
    r = client.get("/openapi.json")
    assert r.status_code == 200
    assert "paths" in r.json()
    assert "/input/event" in r.json()["paths"]
    assert "/input/glyph" in r.json()["paths"]
