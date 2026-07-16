from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app import models
from app.ml.detector import detect_crowd_from_bytes
from app.schemas import CrowdDetectionResult

router = APIRouter(tags=["Crowd Detection"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_SIZE_MB = 10


@router.post("/detect-crowd", response_model=CrowdDetectionResult)
async def detect_crowd(
    image: UploadFile = File(...),
    zone: Optional[str] = Form(None),
    capacity: int = Form(500),
    db: Session = Depends(get_db),
):
    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file type. Use JPEG, PNG or WEBP.")

    contents = await image.read()
    if len(contents) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max {MAX_FILE_SIZE_MB}MB.")

    result = detect_crowd_from_bytes(contents, capacity=capacity)

    # Log to crowd history
    history_entry = models.CrowdHistory(
        zone=zone or "Unassigned",
        people_count=result["people"],
    )
    db.add(history_entry)

    # Auto-generate an alert if risk is critical
    if result["risk"] == "CRITICAL":
        alert = models.Alert(
            type="OVERCROWD",
            zone_name=zone or "Unassigned",
            message=f"Critical crowd density detected in {zone or 'Unassigned'} "
                    f"({result['percent']}% occupancy, {result['people']} people).",
            severity="CRITICAL",
        )
        db.add(alert)

    db.commit()

    return CrowdDetectionResult(
        people=result["people"],
        density=result["density"],
        risk=result["risk"],
        zone=zone,
    )
