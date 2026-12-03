from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_health_and_unconfigured_gemini_error():
    client = TestClient(app)
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    client.post("/api/auth/register", json={"email": "mod@example.com", "password": "Password123!"})

    # Without GEMINI_API_KEY, AI endpoints must return 503 rather than fake outputs
    res = client.post(
        "/api/modules/hooks/analyze",
        json={"mode": "demo", "title": "My Video", "topic": "AI", "script_or_transcript": "Hello world"},
    )
    assert res.status_code == 503


def test_repurposing_and_digital_twin_with_mocked_gemini():
    client = TestClient(app)
    client.post("/api/auth/register", json={"email": "ai@example.com", "password": "Password123!"})

    mock_repurpose = {
        "assets": [
            {
                "format_type": "youtube_shorts",
                "title": "Short Title",
                "content_text": "Hook: Stop building wrappers...",
            }
        ]
    }
    with patch("app.services.modules_service.generate_structured_json", return_value=mock_repurpose):
        rep = client.post(
            "/api/modules/repurpose/generate",
            json={"mode": "real", "title": "Test Video", "source_text": "Full script content here."},
        )
        assert rep.status_code == 200
        assets = rep.json()["assets"]
        assert len(assets) == 1
        asset_id = assets[0]["id"]

        # Edit persisted generated content
        upd = client.put(
            f"/api/modules/repurpose/{asset_id}",
            json={"title": "Edited Short", "content_text": "Updated hook text"},
        )
        assert upd.status_code == 200

        hist = client.get("/api/modules/repurpose/history")
        assert hist.status_code == 200
        assert hist.json()["items"][0]["content_text"] == "Updated hook text"

    mock_twin = {
        "current_strategy": {"summary": "Long-form", "cadence_and_format": "1/wk", "audience_fit": "High"},
        "alternative_strategy": {"summary": "3 Shorts/wk", "cadence_and_format": "3/wk", "audience_fit": "Discovery"},
        "potential_advantages": ["More top-of-funnel reach"],
        "potential_disadvantages": ["Higher editing load"],
        "resource_requirements": ["3 hours/week"],
        "historical_evidence": ["Short #103 reached 63.9k views"],
        "simulation_disclaimer": "Simulation scenario only, not guaranteed future performance.",
    }
    with patch("app.services.modules_service.generate_structured_json", return_value=mock_twin):
        sim = client.post(
            "/api/modules/digital-twin/simulate",
            json={"mode": "real", "scenario_prompt": "What if I post 3 Shorts per week?"},
        )
        assert sim.status_code == 200
        assert "Simulation" in sim.json()["simulation_disclaimer"]
