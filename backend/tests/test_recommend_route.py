"""
Route-level tests for /api/v1/recommend.

Maps to QA doc:
  - TC-01 Happy Case: full recommendation flow returns ranked output
  - TC-02 Negative Case: GLM failure is surfaced gracefully (no 500)
  - TC-03 Edge Case: empty payload returns validation error
"""
from __future__ import annotations

VALID_PAYLOAD = {
    "invoices": [
        {
            "id": "INV-001",
            "client": "Alpha Studio",
            "amount_rm": 2400,
            "issued": "2026-03-15",
            "due": "2026-03-30",
            "status": "overdue_17d",
        }
    ],
    "expenses_upcoming": [
        {
            "id": "EXP-05",
            "item": "Adobe CC subscription",
            "amount_rm": 280,
            "due": "2026-04-20",
        }
    ],
    "messages": [
        {
            "client": "Alpha Studio",
            "date": "2026-04-10",
            "text": "Cashflow tight this month, can extend another 2 weeks?",
        }
    ],
}


def test_health_endpoint(client_with_fake_glm):
    """TC-00: liveness check."""
    resp = client_with_fake_glm.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_recommend_happy_path(client_with_fake_glm):
    """TC-01 Happy Case — full flow returns ranked recommendations."""
    resp = client_with_fake_glm.post("/api/v1/recommend", json=VALID_PAYLOAD)
    assert resp.status_code == 200
    body = resp.json()

    assert body["ok"] is True
    assert len(body["recommendations"]) >= 1

    rec = body["recommendations"][0]
    assert rec["priority"] in {"high", "medium", "low"}
    assert 0 <= rec["confidence"] <= 1
    assert rec["action"]
    assert rec["reasoning"]
    assert isinstance(rec["data_points_used"], list)

    assert body["cash_risk_summary"]["risk_level"] in {"low", "medium", "high"}
    assert body["model"] == "glm-4.6"


def test_recommend_glm_failure_is_graceful(client_with_failing_glm):
    """
    TC-02 Negative Case — when GLM call fails, we never return 500.
    We return 200 with ok=false and an error code.
    """
    resp = client_with_failing_glm.post("/api/v1/recommend", json=VALID_PAYLOAD)
    assert resp.status_code == 200  # graceful, not a server error
    body = resp.json()
    assert body["ok"] is False
    assert body["error"]
    assert body["recommendations"] == []


def test_recommend_rejects_invalid_payload(client_with_fake_glm):
    """TC-03 Edge Case — malformed payload hits Pydantic validation."""
    bad_payload = {"invoices": [{"id": "INV-01"}]}  # missing required fields
    resp = client_with_fake_glm.post("/api/v1/recommend", json=bad_payload)
    assert resp.status_code == 422  # FastAPI validation


def test_recommend_empty_payload_is_accepted(client_with_fake_glm):
    """
    Empty but structurally valid payload should still return 200.
    The GLM decides whether to emit recommendations or assumptions.
    """
    resp = client_with_fake_glm.post("/api/v1/recommend", json={})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
