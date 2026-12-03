import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import CreatorDNAProfile, User


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_user_isolation_and_demo_separation():
    c1 = TestClient(app)
    c2 = TestClient(app)

    r1 = c1.post("/api/auth/register", json={"email": "u1@example.com", "password": "Password123!"})
    r2 = c2.post("/api/auth/register", json={"email": "u2@example.com", "password": "Password123!"})
    u1_id = r1.json()["id"]

    # Insert Creator DNA only for User 1
    db = SessionLocal()
    db.add(
        CreatorDNAProfile(
            user_id=u1_id,
            version=1,
            niche="Robotics Engineering",
            primary_topics_json=["ROS2", "Embedded AI"],
            secondary_topics_json=[],
            target_audience="Hardware engineers",
            preferred_language="English",
            content_format="Tutorials",
            typical_video_duration="15 min",
            communication_style_json={"tone_of_voice": "Technical"},
            content_patterns_json={},
            audience_identity_json={},
            summary="User 1 robotics channel",
        )
    )
    db.commit()
    db.close()

    # User 1 sees their DNA; User 2 does NOT
    dna1 = c1.get("/api/creator-dna")
    dna2 = c2.get("/api/creator-dna")
    assert dna1.json()["has_dna"] is True
    assert dna1.json()["profile"]["niche"] == "Robotics Engineering"
    assert dna2.json()["has_dna"] is False

    # Real overview for disconnected User 2 has channel=None (no fake stats)
    ov_real = c2.get("/api/modules/overview?mode=real")
    assert ov_real.status_code == 200
    assert ov_real.json()["channel"] is None

    # Demo overview is isolated and clearly labelled
    ov_demo = c2.get("/api/modules/overview?mode=demo")
    assert ov_demo.status_code == 200
    assert ov_demo.json()["mode"] == "demo"
    assert ov_demo.json()["channel"]["is_demo"] is True
