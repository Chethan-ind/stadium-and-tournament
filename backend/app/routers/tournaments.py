from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/tournaments", tags=["Tournament Operations"])

VALID_TOURNAMENT_STATUSES = {"UPCOMING", "LIVE", "COMPLETED"}
VALID_MATCH_STATUSES = {"SCHEDULED", "LIVE", "COMPLETED"}


def _to_match_with_zone(match: models.Match, db: Session) -> schemas.MatchWithZoneOut:
    """Attach live occupancy data from the linked zone, if the match has one."""
    zone_status = zone_current = zone_capacity = None
    if match.zone_name:
        zone = db.query(models.Zone).filter(models.Zone.zone_name == match.zone_name).first()
        if zone:
            zone_status = zone.status
            zone_current = zone.current_people
            zone_capacity = zone.capacity
    return schemas.MatchWithZoneOut(
        id=match.id,
        tournament_id=match.tournament_id,
        home_team=match.home_team,
        away_team=match.away_team,
        zone_name=match.zone_name,
        match_time=match.match_time,
        status=match.status,
        home_score=match.home_score,
        away_score=match.away_score,
        zone_status=zone_status,
        zone_current=zone_current,
        zone_capacity=zone_capacity,
    )


# ---- Dashboard (registered before /{tournament_id} so the literal path always wins) ----
@router.get("/dashboard/summary", response_model=schemas.TournamentDashboardOut)
def tournament_dashboard(db: Session = Depends(get_db)):
    tournaments = db.query(models.Tournament).all()
    matches = db.query(models.Match).all()

    upcoming = [m for m in matches if m.status == "SCHEDULED"]
    live = [m for m in matches if m.status == "LIVE"]
    completed = [m for m in matches if m.status == "COMPLETED"]

    next_match = None
    future_scheduled = sorted(
        [m for m in upcoming if m.match_time], key=lambda m: m.match_time
    )
    if future_scheduled:
        next_match = _to_match_with_zone(future_scheduled[0], db)

    live_match_list = [_to_match_with_zone(m, db) for m in sorted(live, key=lambda m: m.match_time)]

    recent_results = [
        _to_match_with_zone(m, db)
        for m in sorted(completed, key=lambda m: m.match_time, reverse=True)[:5]
    ]

    return schemas.TournamentDashboardOut(
        total_tournaments=len(tournaments),
        live_tournaments=len([t for t in tournaments if t.status == "LIVE"]),
        upcoming_matches=len(upcoming),
        live_matches=len(live),
        completed_matches=len(completed),
        next_match=next_match,
        live_match_list=live_match_list,
        recent_results=recent_results,
    )


# ---- Tournaments CRUD ----
@router.get("", response_model=List[schemas.TournamentOut])
def list_tournaments(db: Session = Depends(get_db)):
    return db.query(models.Tournament).order_by(models.Tournament.start_date).all()


@router.post("", response_model=schemas.TournamentOut, status_code=201)
def create_tournament(payload: schemas.TournamentCreate, db: Session = Depends(get_db)):
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="end_date cannot be before start_date")
    if payload.status and payload.status not in VALID_TOURNAMENT_STATUSES:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(VALID_TOURNAMENT_STATUSES)}")

    tournament = models.Tournament(**payload.model_dump())
    db.add(tournament)
    db.commit()
    db.refresh(tournament)
    return tournament


@router.get("/{tournament_id}", response_model=schemas.TournamentDetailOut)
def get_tournament(tournament_id: int, db: Session = Depends(get_db)):
    tournament = db.query(models.Tournament).filter(models.Tournament.id == tournament_id).first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")

    matches = (
        db.query(models.Match)
        .filter(models.Match.tournament_id == tournament_id)
        .order_by(models.Match.match_time)
        .all()
    )
    return schemas.TournamentDetailOut(
        id=tournament.id,
        name=tournament.name,
        sport=tournament.sport,
        venue=tournament.venue,
        start_date=tournament.start_date,
        end_date=tournament.end_date,
        status=tournament.status,
        matches=[_to_match_with_zone(m, db) for m in matches],
    )


@router.patch("/{tournament_id}", response_model=schemas.TournamentOut)
def update_tournament(tournament_id: int, payload: schemas.TournamentUpdate, db: Session = Depends(get_db)):
    tournament = db.query(models.Tournament).filter(models.Tournament.id == tournament_id).first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")

    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] not in VALID_TOURNAMENT_STATUSES:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(VALID_TOURNAMENT_STATUSES)}")

    new_start = data.get("start_date", tournament.start_date)
    new_end = data.get("end_date", tournament.end_date)
    if new_end < new_start:
        raise HTTPException(status_code=400, detail="end_date cannot be before start_date")

    for field, value in data.items():
        setattr(tournament, field, value)

    db.commit()
    db.refresh(tournament)
    return tournament


@router.delete("/{tournament_id}", status_code=204)
def delete_tournament(tournament_id: int, db: Session = Depends(get_db)):
    tournament = db.query(models.Tournament).filter(models.Tournament.id == tournament_id).first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    db.delete(tournament)
    db.commit()
    return None


# ---- Matches (nested under a tournament) ----
@router.get("/{tournament_id}/matches", response_model=List[schemas.MatchWithZoneOut])
def list_matches(tournament_id: int, db: Session = Depends(get_db)):
    tournament = db.query(models.Tournament).filter(models.Tournament.id == tournament_id).first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    matches = (
        db.query(models.Match)
        .filter(models.Match.tournament_id == tournament_id)
        .order_by(models.Match.match_time)
        .all()
    )
    return [_to_match_with_zone(m, db) for m in matches]


@router.post("/{tournament_id}/matches", response_model=schemas.MatchOut, status_code=201)
def create_match(tournament_id: int, payload: schemas.MatchCreate, db: Session = Depends(get_db)):
    tournament = db.query(models.Tournament).filter(models.Tournament.id == tournament_id).first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    if payload.status and payload.status not in VALID_MATCH_STATUSES:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(VALID_MATCH_STATUSES)}")
    if payload.zone_name:
        zone_exists = db.query(models.Zone).filter(models.Zone.zone_name == payload.zone_name).first()
        if not zone_exists:
            raise HTTPException(status_code=400, detail=f"Unknown zone_name '{payload.zone_name}'")

    match = models.Match(tournament_id=tournament_id, **payload.model_dump())
    db.add(match)
    db.commit()
    db.refresh(match)
    return match


# ---- Single match update/delete (3-segment literal path, no collision with /{tournament_id}) ----
@router.patch("/matches/{match_id}", response_model=schemas.MatchOut)
def update_match(match_id: int, payload: schemas.MatchUpdate, db: Session = Depends(get_db)):
    match = db.query(models.Match).filter(models.Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] not in VALID_MATCH_STATUSES:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(VALID_MATCH_STATUSES)}")
    if "zone_name" in data and data["zone_name"]:
        zone_exists = db.query(models.Zone).filter(models.Zone.zone_name == data["zone_name"]).first()
        if not zone_exists:
            raise HTTPException(status_code=400, detail=f"Unknown zone_name '{data['zone_name']}'")

    for field, value in data.items():
        setattr(match, field, value)

    db.commit()
    db.refresh(match)
    return match


@router.delete("/matches/{match_id}", status_code=204)
def delete_match(match_id: int, db: Session = Depends(get_db)):
    match = db.query(models.Match).filter(models.Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    db.delete(match)
    db.commit()
    return None
