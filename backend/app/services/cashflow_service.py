"""
Cash-flow service — orchestrates a single /recommend call.

Router → CashFlowService → GLMService → Z.AI API

Keeping this layer thin and typed lets us:
  - Test routing logic without hitting the model
  - Swap GLMService implementations (e.g. for offline tests)
  - Add non-GLM enrichment (e.g. XGBoost risk score) here later
"""
from __future__ import annotations

import logging

from app.models.schemas import (
    CashRiskSummary,
    Recommendation,
    RecommendRequest,
    RecommendResponse,
)
from app.prompts.cash_flow_prompts import (
    CASH_FLOW_ADVISOR_SYSTEM,
    FEW_SHOT_CHASE_PRIORITY,
)
from app.services.glm_service import GLMService

logger = logging.getLogger(__name__)


class CashFlowService:
    def __init__(self, glm: GLMService | None = None):
        self._glm = glm or GLMService()

    def recommend(self, req: RecommendRequest) -> RecommendResponse:
        """
        Produce ranked recommendations + risk summary for one user session.
        Returns a typed response even when GLM fails (graceful degradation).
        """
        payload = req.model_dump()

        result = self._glm.reason(
            system_prompt=CASH_FLOW_ADVISOR_SYSTEM,
            user_payload=payload,
            task="recommend_chase_priority",
            few_shot=FEW_SHOT_CHASE_PRIORITY,
        )

        if not result.ok or result.data is None:
            return RecommendResponse(
                ok=False,
                error=result.error or "unknown_error",
                model=result.model,
            )

        # Shape GLM output into our typed response. If GLM returns junk,
        # fall back to an empty-but-valid response rather than 500.
        try:
            recs = [
                Recommendation(**r) for r in result.data.get("recommendations", [])
            ]
            raw_risk = result.data.get("cash_risk_summary")
            risk = CashRiskSummary(**raw_risk) if raw_risk else None
            assumptions = result.data.get("assumptions", [])

            return RecommendResponse(
                ok=True,
                recommendations=recs,
                cash_risk_summary=risk,
                assumptions=assumptions if isinstance(assumptions, list) else [],
                model=result.model,
                cached=result.cached,
            )
        except Exception as e:
            # Model returned structurally invalid JSON (wrong field types,
            # missing required keys, etc.). Surface gracefully.
            logger.warning("GLM response shape mismatch: %s", e)
            return RecommendResponse(
                ok=False,
                error=f"schema_mismatch: {type(e).__name__}",
                model=result.model,
            )
