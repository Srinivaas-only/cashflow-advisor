"""
Pytest fixtures.
Provides a mock GLM so tests run with zero API cost and zero flakiness.
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.routers.recommend import get_service
from app.services.cashflow_service import CashFlowService
from app.services.glm_service import GLMResult


class FakeGLMService:
    """Drop-in stand-in for GLMService. Records calls, returns canned data."""

    def __init__(self, canned: dict[str, Any] | None = None, ok: bool = True):
        self.canned = canned or _default_ok_response()
        self.ok = ok
        self.calls: list[dict[str, Any]] = []

    def reason(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
        task: str,
        few_shot: list[dict[str, str]] | None = None,
    ) -> GLMResult:
        self.calls.append(
            {"system": system_prompt, "payload": user_payload, "task": task}
        )
        if self.ok:
            return GLMResult(ok=True, data=self.canned, model="glm-4.6")
        return GLMResult(
            ok=False, data=None, error="simulated_failure", model="glm-4.6"
        )


def _default_ok_response() -> dict[str, Any]:
    return {
        "recommendations": [
            {
                "id": "rec-1",
                "action": "Send partial-payment proposal to Alpha Studio.",
                "target": "INV-001 — Alpha Studio",
                "priority": "high",
                "impact_rm": 1200.0,
                "confidence": 0.75,
                "reasoning": "Overdue 17 days and client flagged delay.",
                "data_points_used": ["invoices[0].status", "messages[0]"],
            }
        ],
        "cash_risk_summary": {
            "risk_level": "medium",
            "projected_shortfall_rm": 1200.0,
            "days_until_crunch": 14,
            "key_drivers": ["Alpha Studio delay"],
        },
        "assumptions": [],
    }


@pytest.fixture
def fake_glm_ok() -> FakeGLMService:
    return FakeGLMService(ok=True)


@pytest.fixture
def fake_glm_fail() -> FakeGLMService:
    return FakeGLMService(ok=False)


@pytest.fixture
def client_with_fake_glm(fake_glm_ok: FakeGLMService) -> TestClient:
    app = create_app()

    def _override() -> CashFlowService:
        return CashFlowService(glm=fake_glm_ok)  # type: ignore[arg-type]

    app.dependency_overrides[get_service] = _override
    return TestClient(app)


@pytest.fixture
def client_with_failing_glm(fake_glm_fail: FakeGLMService) -> TestClient:
    app = create_app()

    def _override() -> CashFlowService:
        return CashFlowService(glm=fake_glm_fail)  # type: ignore[arg-type]

    app.dependency_overrides[get_service] = _override
    return TestClient(app)
