import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from app.security import decrypt_secret, encrypt_secret, hash_password, verify_password


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_encryption_and_password_hashing():
    secret = "ya29.a0AfH6SMBx-test-oauth-refresh-token"
    encrypted = encrypt_secret(secret)
    assert encrypted != secret
    assert decrypt_secret(encrypted) == secret

    pw_hash = hash_password("StrongPass123!")
    assert pw_hash != "StrongPass123!"
    assert verify_password("StrongPass123!", pw_hash) is True
    assert verify_password("WrongPass", pw_hash) is False


def test_auth_lifecycle_and_oauth_guard():
    client = TestClient(app)

    # Unauthenticated check
    res = client.get("/api/auth/youtube/status")
    assert res.status_code == 401

    # Register
    reg = client.post(
        "/api/auth/register",
        json={"email": "creator1@example.com", "password": "Password123!", "full_name": "Creator One"},
    )
    assert reg.status_code == 201
    assert reg.json()["email"] == "creator1@example.com"

    # Session cookie works
    status = client.get("/api/auth/status")
    assert status.status_code == 200
    assert status.json()["authenticated"] is True

    # Google OAuth without credentials returns 503 instead of faking success
    oauth = client.get("/api/auth/google/start")
    assert oauth.status_code == 503

    # Logout
    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/auth/status").json()["authenticated"] is False

    # Login again & delete account
    login = client.post(
        "/api/auth/login",
        json={"email": "creator1@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    deleted = client.delete("/api/auth/account")
    assert deleted.status_code == 200
    assert client.get("/api/auth/status").json()["authenticated"] is False
