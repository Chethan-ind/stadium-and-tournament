from fastapi import APIRouter
from app.schemas import GateStatusInput, GateRecommendation
from app.ml.predictor import recommend_gate

router = APIRouter(prefix="/gates", tags=["Gate Optimization"])


@router.post("/recommend", response_model=GateRecommendation)
def recommend(payload: GateStatusInput):
    best_gate, reduction = recommend_gate(payload.gates)
    return GateRecommendation(
        recommended_gate=best_gate,
        reason=f"{best_gate} has the lowest current occupancy, redirecting visitors here "
               f"balances load across all entrances.",
        expected_congestion_reduction=reduction,
    )
