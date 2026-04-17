"""
/recommend router — primary decision intelligence endpoint.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.models.schemas import RecommendRequest, RecommendResponse
from app.services.cashflow_service import CashFlowService

router = APIRouter(prefix="/api/v1", tags=["recommendations"])


def get_service() -> CashFlowService:
    """FastAPI dependency — lets us swap in a mock for tests."""
    return CashFlowService()


@router.post("/recommend", response_model=RecommendResponse)
def recommend(
    req: RecommendRequest,
    svc: CashFlowService = Depends(get_service),
) -> RecommendResponse:
    """
    Take structured invoices/expenses + unstructured client messages,
    return ranked recommendations with explanations.

    Returns 200 with ok=false on GLM failures — we never leak 500s to
    the frontend. The UI shows a friendly fallback state.
    """
    return svc.recommend(req)


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness probe for CI / monitoring."""
    return {"status": "ok"}
