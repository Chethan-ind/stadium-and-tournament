"""
Basic API test suite for Stadium Guardian AI backend.
Run with: pytest -v  (from the backend/ directory)
"""
import io
import os
import sys

import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["DATABASE_URL"] = "sqlite:///./test_stadium.db"

from main import app  # noqa: E402
from app.database import Base, engine  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True, scope="module")
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_stadium.db"):
        os.remove("./test_stadium.db")


def _fake_jpeg_bytes():
    img = Image.new("RGB", (200, 200), color=(120, 120, 120))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


def test_register_and_login():
    resp = client.post("/api/auth/register", json={
        "name": "Test Operator",
        "email": "operator@test.com",
        "password": "TestPass123",
    })
    assert resp.status_code == 200
    assert resp.json()["email"] == "operator@test.com"

    resp = client.post("/api/auth/login", json={
        "email": "operator@test.com",
        "password": "TestPass123",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_register_duplicate_email_fails():
    client.post("/api/auth/register", json={
        "name": "Dup", "email": "dup@test.com", "password": "pass1234",
    })
    resp = client.post("/api/auth/register", json={
        "name": "Dup2", "email": "dup@test.com", "password": "pass1234",
    })
    assert resp.status_code == 400


def test_login_wrong_password_fails():
    client.post("/api/auth/register", json={
        "name": "Someone", "email": "someone@test.com", "password": "correctpass",
    })
    resp = client.post("/api/auth/login", json={
        "email": "someone@test.com", "password": "wrongpass",
    })
    assert resp.status_code == 401


def test_zones_empty_list():
    resp = client.get("/api/zones")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_detect_crowd_endpoint():
    image_bytes = _fake_jpeg_bytes()
    resp = client.post(
        "/api/detect-crowd",
        files={"image": ("test.jpg", image_bytes, "image/jpeg")},
        data={"zone": "Gate A", "capacity": "500"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "people" in body
    assert body["density"] in {"LOW", "MEDIUM", "HIGH"}
    assert body["risk"] in {"LOW", "MODERATE", "HIGH", "CRITICAL"}


def test_detect_crowd_rejects_bad_filetype():
    resp = client.post(
        "/api/detect-crowd",
        files={"image": ("test.txt", b"not an image", "text/plain")},
        data={"zone": "Gate A"},
    )
    assert resp.status_code == 400


def test_gate_recommendation():
    resp = client.post("/api/gates/recommend", json={
        "gates": {"Gate A": 90, "Gate B": 40, "Gate C": 55}
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["recommended_gate"] == "Gate B"


def test_alerts_list():
    resp = client.get("/api/alerts", params={"resolved": False})
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_chatbot_reply():
    resp = client.post("/api/assistant/chat", json={"message": "Which gate has less crowd?"})
    assert resp.status_code == 200
    assert "reply" in resp.json()


def test_dashboard_summary():
    resp = client.get("/api/dashboard/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert "total_visitors" in body
    assert "safety_score" in body


def test_tournament_dashboard_summary_empty():
    resp = client.get("/api/tournaments/dashboard/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_tournaments"] == 0
    assert body["live_matches"] == 0
    assert body["next_match"] is None


def test_create_tournament():
    resp = client.post("/api/tournaments", json={
        "name": "Test Cup",
        "sport": "Football",
        "start_date": "2026-08-01T10:00:00",
        "end_date": "2026-08-10T10:00:00",
    })
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Test Cup"
    assert body["status"] == "UPCOMING"


def test_create_tournament_rejects_bad_dates():
    resp = client.post("/api/tournaments", json={
        "name": "Backwards Cup",
        "start_date": "2026-08-10T10:00:00",
        "end_date": "2026-08-01T10:00:00",
    })
    assert resp.status_code == 400


def test_get_tournament_not_found():
    resp = client.get("/api/tournaments/99999")
    assert resp.status_code == 404


def test_create_and_list_matches():
    tournament = client.post("/api/tournaments", json={
        "name": "Match Cup",
        "start_date": "2026-09-01T10:00:00",
        "end_date": "2026-09-05T10:00:00",
    }).json()

    resp = client.post(f"/api/tournaments/{tournament['id']}/matches", json={
        "home_team": "Falcons",
        "away_team": "Titans",
        "match_time": "2026-09-01T14:00:00",
    })
    assert resp.status_code == 201
    match = resp.json()
    assert match["status"] == "SCHEDULED"

    resp = client.get(f"/api/tournaments/{tournament['id']}/matches")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_create_match_rejects_unknown_zone():
    tournament = client.post("/api/tournaments", json={
        "name": "Zone Cup",
        "start_date": "2026-09-01T10:00:00",
        "end_date": "2026-09-05T10:00:00",
    }).json()

    resp = client.post(f"/api/tournaments/{tournament['id']}/matches", json={
        "home_team": "A", "away_team": "B",
        "zone_name": "Nonexistent Zone",
        "match_time": "2026-09-01T14:00:00",
    })
    assert resp.status_code == 400


def test_create_match_missing_tournament_404():
    resp = client.post("/api/tournaments/99999/matches", json={
        "home_team": "A", "away_team": "B", "match_time": "2026-09-01T14:00:00",
    })
    assert resp.status_code == 404


def test_update_match_score_and_status():
    tournament = client.post("/api/tournaments", json={
        "name": "Score Cup",
        "start_date": "2026-09-01T10:00:00",
        "end_date": "2026-09-05T10:00:00",
    }).json()
    match = client.post(f"/api/tournaments/{tournament['id']}/matches", json={
        "home_team": "A", "away_team": "B", "match_time": "2026-09-01T14:00:00",
    }).json()

    resp = client.patch(f"/api/tournaments/matches/{match['id']}", json={
        "status": "COMPLETED", "home_score": 2, "away_score": 0,
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "COMPLETED"
    assert body["home_score"] == 2


def test_delete_tournament_cascades_matches():
    tournament = client.post("/api/tournaments", json={
        "name": "Delete Cup",
        "start_date": "2026-09-01T10:00:00",
        "end_date": "2026-09-05T10:00:00",
    }).json()
    match = client.post(f"/api/tournaments/{tournament['id']}/matches", json={
        "home_team": "A", "away_team": "B", "match_time": "2026-09-01T14:00:00",
    }).json()

    resp = client.delete(f"/api/tournaments/{tournament['id']}")
    assert resp.status_code == 204

    resp = client.patch(f"/api/tournaments/matches/{match['id']}", json={"status": "LIVE"})
    assert resp.status_code == 404
