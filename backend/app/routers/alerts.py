from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=List[schemas.AlertOut])
def list_alerts(resolved: bool = False, db: Session = Depends(get_db)):
    query = db.query(models.Alert).filter(models.Alert.resolved == resolved)
    return query.order_by(models.Alert.time.desc()).all()


@router.post("/{alert_id}/resolve", response_model=schemas.AlertOut)
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(models.Alert).filter(models.Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.resolved = True
    db.commit()
    db.refresh(alert)
    return alert
