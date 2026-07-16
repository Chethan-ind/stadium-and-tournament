from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="operator")  # admin | operator
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)
    zone_name = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False)
    current_people = Column(Integer, default=0)
    status = Column(String, default="LOW")  # LOW | MEDIUM | HIGH
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, nullable=False)          # OVERCROWD | RAPID_INCREASE | BLOCKED_EXIT
    zone_name = Column(String, nullable=True)
    message = Column(String, nullable=False)
    severity = Column(String, default="WARNING")    # INFO | WARNING | CRITICAL
    time = Column(DateTime(timezone=True), server_default=func.now())
    resolved = Column(Boolean, default=False)


class CrowdHistory(Base):
    __tablename__ = "crowd_history"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    zone = Column(String, nullable=False)
    people_count = Column(Integer, nullable=False)
    weather = Column(String, default="Clear")
    event_status = Column(String, default="Ongoing")  # PreMatch | Ongoing | PostMatch


class Tournament(Base):
    __tablename__ = "tournaments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    sport = Column(String, default="Football")
    venue = Column(String, nullable=True)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    status = Column(String, default="UPCOMING")  # UPCOMING | LIVE | COMPLETED
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    matches = relationship("Match", back_populates="tournament", cascade="all, delete-orphan")


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    tournament_id = Column(Integer, ForeignKey("tournaments.id"), nullable=False)
    home_team = Column(String, nullable=False)
    away_team = Column(String, nullable=False)
    zone_name = Column(String, nullable=True)  # linked stadium zone/gate for crowd correlation
    match_time = Column(DateTime(timezone=True), nullable=False)
    status = Column(String, default="SCHEDULED")  # SCHEDULED | LIVE | COMPLETED
    home_score = Column(Integer, default=0)
    away_score = Column(Integer, default=0)

    tournament = relationship("Tournament", back_populates="matches")
