from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app import models
from app.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    message = payload.message.lower()
    zones = db.query(models.Zone).all()

    if "less crowd" in message or "least crowd" in message or "quietest" in message:
        if not zones:
            return ChatResponse(reply="No zone data available yet.")
        quietest = min(zones, key=lambda z: (z.current_people / z.capacity) if z.capacity else 0)
        pct = round((quietest.current_people / quietest.capacity) * 100, 1) if quietest.capacity else 0
        return ChatResponse(reply=f"{quietest.zone_name} currently has {pct}% occupancy. Recommended entrance.")

    if "most crowd" in message or "busiest" in message or "avoid" in message:
        if not zones:
            return ChatResponse(reply="No zone data available yet.")
        busiest = max(zones, key=lambda z: (z.current_people / z.capacity) if z.capacity else 0)
        pct = round((busiest.current_people / busiest.capacity) * 100, 1) if busiest.capacity else 0
        return ChatResponse(reply=f"{busiest.zone_name} is the busiest at {pct}% occupancy. Consider avoiding it.")

    if "alert" in message:
        open_alerts = db.query(models.Alert).filter(models.Alert.resolved == False).count()  # noqa: E712
        return ChatResponse(reply=f"There are currently {open_alerts} active alert(s).")

    if "safe" in message or "safety" in message:
        return ChatResponse(
            reply="Overall stadium safety score is calculated from zone occupancy and active alerts. "
                  "Check the dashboard for the live safety score."
        )

    return ChatResponse(
        reply="I can help with gate recommendations, zone crowd levels, and active alerts. "
              "Try asking: 'Which gate has less crowd?'"
    )
