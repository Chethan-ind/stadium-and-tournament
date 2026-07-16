from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models
from app.ml.predictor import predict_next_30min
from app.schemas import PredictionOut

router = APIRouter(prefix="/predict", tags=["Crowd Prediction"])


@router.get("/{zone_name}", response_model=PredictionOut)
def predict_zone(zone_name: str, db: Session = Depends(get_db)):
    zone = db.query(models.Zone).filter(models.Zone.zone_name == zone_name).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    history = (
        db.query(models.CrowdHistory)
        .filter(models.CrowdHistory.zone == zone_name)
        .order_by(models.CrowdHistory.timestamp.asc())
        .all()
    )
    counts = [h.people_count for h in history] or [zone.current_people]

    result = predict_next_30min(counts, zone.capacity)

    return PredictionOut(
        zone=zone_name,
        current_people=zone.current_people,
        predicted_increase_percent=result["predicted_increase_percent"],
        predicted_people_30min=result["predicted_people_30min"],
        risk=result["risk"],
    )
