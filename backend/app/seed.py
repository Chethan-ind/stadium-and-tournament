"""Seed the database with demo stadium data so the dashboard isn't empty
on first run. Run with: python -m app.seed
"""
import random
from datetime import datetime, timedelta

from app.database import SessionLocal, engine, Base
from app import models
from app.auth import hash_password

Base.metadata.create_all(bind=engine)


def seed():
    db = SessionLocal()
    try:
        if db.query(models.User).count() == 0:
            admin = models.User(
                name="Stadium Admin",
                email="admin@stadiumguardian.ai",
                password_hash=hash_password("Admin@123"),
                role="admin",
            )
            db.add(admin)

        if db.query(models.Zone).count() == 0:
            zones_seed = [
                ("Entrance Gate A", 5000, 4200),
                ("Entrance Gate B", 4000, 1600),
                ("Entrance Gate C", 4500, 2475),
                ("Food Court", 3000, 1200),
                ("Parking Area", 8000, 3000),
                ("Exit Zone", 3500, 900),
            ]
            for name, capacity, current in zones_seed:
                pct = (current / capacity) * 100
                status = "HIGH" if pct >= 75 else "MEDIUM" if pct >= 40 else "LOW"
                db.add(models.Zone(
                    zone_name=name, capacity=capacity,
                    current_people=current, status=status,
                ))

                # seed some crowd history for predictions
                base = max(50, int(current * 0.6))
                for i in range(8):
                    ts = datetime.utcnow() - timedelta(minutes=(8 - i) * 10)
                    count = int(base + (current - base) * (i / 7) + random.randint(-30, 30))
                    entry = models.CrowdHistory(
                        zone=name, people_count=max(0, count),
                        weather="Clear", event_status="Ongoing",
                    )
                    entry.timestamp = ts
                    db.add(entry)

        if db.query(models.Alert).count() == 0:
            db.add(models.Alert(
                type="OVERCROWD", zone_name="Entrance Gate A",
                message="Entrance Gate A at 84% capacity (4200/5000).",
                severity="CRITICAL",
            ))
            db.add(models.Alert(
                type="RAPID_INCREASE", zone_name="Food Court",
                message="Rapid crowd increase detected in Food Court over last 10 minutes.",
                severity="WARNING",
            ))
            db.add(models.Alert(
                type="BLOCKED_EXIT", zone_name="Exit Zone",
                message="Partial obstruction reported near Exit Zone gate 2.",
                severity="INFO",
            ))

        if db.query(models.Tournament).count() == 0:
            now = datetime.utcnow()
            tournament = models.Tournament(
                name="Stadium Guardian Invitational 2026",
                sport="Football",
                venue="Main Arena",
                start_date=now - timedelta(days=2),
                end_date=now + timedelta(days=5),
                status="LIVE",
            )
            db.add(tournament)
            db.flush()  # get tournament.id before inserting matches

            matches_seed = [
                # completed
                dict(home_team="Falcons", away_team="Titans", zone_name="Entrance Gate C",
                     match_time=now - timedelta(hours=6), status="COMPLETED", home_score=2, away_score=1),
                # live, tied to a real zone so the dashboard shows live occupancy
                dict(home_team="Sharks", away_team="Wolves", zone_name="Entrance Gate A",
                     match_time=now - timedelta(minutes=40), status="LIVE", home_score=1, away_score=1),
                # upcoming
                dict(home_team="Eagles", away_team="Panthers", zone_name="Entrance Gate B",
                     match_time=now + timedelta(hours=3), status="SCHEDULED", home_score=0, away_score=0),
                dict(home_team="Titans", away_team="Sharks", zone_name="Food Court",
                     match_time=now + timedelta(days=1), status="SCHEDULED", home_score=0, away_score=0),
            ]
            for m in matches_seed:
                db.add(models.Match(tournament_id=tournament.id, **m))

        db.commit()
        print("Database seeded successfully.")
        print("Login with: admin@stadiumguardian.ai / Admin@123")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
