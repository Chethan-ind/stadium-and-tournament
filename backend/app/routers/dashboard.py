from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app import models

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    zones = db.query(models.Zone).all()
    total_visitors = sum(z.current_people for z in zones)
    active_zones = len(zones)
    active_alerts = db.query(models.Alert).filter(models.Alert.resolved == False).count()  # noqa: E712

    if zones:
        avg_load = sum((z.current_people / z.capacity) if z.capacity else 0 for z in zones) / len(zones)
        safety_score = max(0, round(100 - (avg_load * 100 * 0.6) - (active_alerts * 3), 1))
    else:
        safety_score = 100.0

    return {
        "total_visitors": total_visitors,
        "active_zones": active_zones,
        "safety_score": safety_score,
        "active_alerts": active_alerts,
        "zones": [
            {
                "name": z.zone_name,
                "capacity": z.capacity,
                "current": z.current_people,
                "status": z.status,
            }
            for z in zones
        ],
    }
