from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas
from app.config import settings

router = APIRouter(prefix="/zones", tags=["Stadium Zones"])


def _status_for(current: int, capacity: int) -> str:
    if capacity == 0:
        return "LOW"
    pct = (current / capacity) * 100
    if pct >= settings.MEDIUM_THRESHOLD:
        return "HIGH"
    if pct >= settings.LOW_THRESHOLD:
        return "MEDIUM"
    return "LOW"


@router.get("", response_model=List[schemas.ZoneOut])
def list_zones(db: Session = Depends(get_db)):
    return db.query(models.Zone).all()


@router.get("/{zone_id}", response_model=schemas.ZoneOut)
def get_zone(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(models.Zone).filter(models.Zone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    return zone


@router.patch("/{zone_id}", response_model=schemas.ZoneOut)
def update_zone(zone_id: int, payload: schemas.ZoneUpdate, db: Session = Depends(get_db)):
    zone = db.query(models.Zone).filter(models.Zone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    zone.current_people = payload.current_people
    zone.status = _status_for(zone.current_people, zone.capacity)
    db.commit()
    db.refresh(zone)

    # auto alert on high occupancy
    pct = (zone.current_people / zone.capacity) * 100 if zone.capacity else 0
    if pct >= settings.ALERT_THRESHOLD:
        alert = models.Alert(
            type="OVERCROWD",
            zone_name=zone.zone_name,
            message=f"{zone.zone_name} at {round(pct,1)}% capacity ({zone.current_people}/{zone.capacity}).",
            severity="CRITICAL",
        )
        db.add(alert)
        db.commit()

    return zone
