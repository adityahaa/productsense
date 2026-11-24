import time

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Tests never use a person's API key, even if a local .env exists.
    from app.main import create_app
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_FREE_TIER_CONFIRMED", raising=False)
    monkeypatch.delenv("GEMINI_PUBLIC_DATA_CONFIRMED", raising=False)
    with TestClient(create_app(data_dir=tmp_path)) as test_client:
        yield test_client


def settled(client, session_id):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        response = client.get(f"/api/sessions/{session_id}")
        assert response.status_code == 200, response.text
        session = response.json()
        if session["status"] != "running":
            return session
        time.sleep(0.02)
    raise AssertionError("Background workflow did not settle within 10 seconds")


def create_demo(client, mode="demo"):
    response = client.post("/api/sessions/demo", json={"mode": mode})
    assert response.status_code in (200, 201), response.text
    return response.json()


def analyze_demo(client):
    session = create_demo(client)
    response = client.post(f"/api/sessions/{session['id']}/analyze")
    assert response.status_code in (200, 202), response.text
    session = settled(client, session["id"])
    assert session["status"] == "awaiting_approval", session
    return session


def complete_demo(client, corrections="Validate keyboard-only access before release."):
    session = analyze_demo(client)
    response = client.post(f"/api/sessions/{session['id']}/approve", json={
        "opportunity_id": session["opportunities"][0]["id"],
        "corrections": corrections,
    })
    assert response.status_code in (200, 202), response.text
    session = settled(client, session["id"])
    assert session["status"] == "complete", session
    return session
