from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


# ---- Auth ----
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: Optional[str] = "operator"


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ---- Zones ----
class ZoneOut(BaseModel):
    id: int
    zone_name: str
    capacity: int
    current_people: int
    status: str

    class Config:
        from_attributes = True


class ZoneUpdate(BaseModel):
    current_people: int


# ---- Alerts ----
class AlertOut(BaseModel):
    id: int
    type: str
    zone_name: Optional[str]
    message: str
    severity: str
    time: datetime
    resolved: bool

    class Config:
        from_attributes = True


# ---- Crowd Detection ----
class CrowdDetectionResult(BaseModel):
    people: int
    density: str
    risk: str
    zone: Optional[str] = None


class GateStatusInput(BaseModel):
    gates: dict  # {"Gate A": 90, "Gate B": 40, "Gate C": 55}


class GateRecommendation(BaseModel):
    recommended_gate: str
    reason: str
    expected_congestion_reduction: float


class PredictionOut(BaseModel):
    zone: str
    current_people: int
    predicted_increase_percent: float
    predicted_people_30min: int
    risk: str


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


# ---- Tournaments ----
class TournamentCreate(BaseModel):
    name: str
    sport: Optional[str] = "Football"
    venue: Optional[str] = None
    start_date: datetime
    end_date: datetime
    status: Optional[str] = "UPCOMING"


class TournamentUpdate(BaseModel):
    name: Optional[str] = None
    sport: Optional[str] = None
    venue: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[str] = None


class TournamentOut(BaseModel):
    id: int
    name: str
    sport: str
    venue: Optional[str]
    start_date: datetime
    end_date: datetime
    status: str

    class Config:
        from_attributes = True


class TournamentDetailOut(TournamentOut):
    matches: list["MatchWithZoneOut"] = []

    class Config:
        from_attributes = True


# ---- Matches ----
class MatchCreate(BaseModel):
    home_team: str
    away_team: str
    zone_name: Optional[str] = None
    match_time: datetime
    status: Optional[str] = "SCHEDULED"


class MatchUpdate(BaseModel):
    home_team: Optional[str] = None
    away_team: Optional[str] = None
    zone_name: Optional[str] = None
    match_time: Optional[datetime] = None
    status: Optional[str] = None
    home_score: Optional[int] = None
    away_score: Optional[int] = None


class MatchOut(BaseModel):
    id: int
    tournament_id: int
    home_team: str
    away_team: str
    zone_name: Optional[str]
    match_time: datetime
    status: str
    home_score: int
    away_score: int

    class Config:
        from_attributes = True


class MatchWithZoneOut(MatchOut):
    """Match enriched with live occupancy from its linked stadium zone, if any."""
    zone_status: Optional[str] = None
    zone_current: Optional[int] = None
    zone_capacity: Optional[int] = None


class TournamentDashboardOut(BaseModel):
    total_tournaments: int
    live_tournaments: int
    upcoming_matches: int
    live_matches: int
    completed_matches: int
    next_match: Optional[MatchWithZoneOut] = None
    live_match_list: list[MatchWithZoneOut] = []
    recent_results: list[MatchWithZoneOut] = []


TournamentDetailOut.model_rebuild()
