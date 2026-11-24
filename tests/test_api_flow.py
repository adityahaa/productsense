from io import BytesIO
import json
import zipfile

from conftest import analyze_demo, complete_demo, create_demo, settled


def test_initial_page_and_config_are_key_free(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "ProductSense" in page.text
    config = client.get("/api/config").json()
    assert config["gemini_ready"] is False
    assert "api_key" not in json.dumps(config).lower()
    assert config["limits"]["max_rows"] <= 30
    assert client.get('/.env').status_code == 404
    assert client.get('/static/../.env').status_code == 404


def test_demo_links_are_public_issues_and_prd_waits_for_approval(client):
    session = analyze_demo(client)
    assert not session.get("prd_markdown")
    assert session["calls_used"] == 0
    evidence_ids = {row["id"] for row in session["feedback"]}
    assert len(evidence_ids) >= 10
    for row in session["feedback"]:
        assert row["source_url"] == "https://github.com/excalidraw/excalidraw/issues/" + row["id"].removeprefix("EX-")
    for opportunity in session["opportunities"]:
        assert opportunity["evidence_ids"]
        assert set(opportunity["evidence_ids"]).issubset(evidence_ids)
        assert opportunity["rationale"]
    response = client.get(f"/api/sessions/{session['id']}/export?format=md")
    assert response.status_code in (400, 409)


def test_approval_rejects_wrong_stage_and_unknown_opportunity(client):
    session = create_demo(client)
    premature = client.post(f"/api/sessions/{session['id']}/approve", json={"opportunity_id": "not-real"})
    assert premature.status_code in (400, 409)
    session = analyze_demo(client)
    unknown = client.post(f"/api/sessions/{session['id']}/approve", json={"opportunity_id": "not-real"})
    assert unknown.status_code in (400, 404, 422)
    assert settled(client, session["id"])["status"] == "awaiting_approval"


def test_complete_approval_edit_export_flow(client):
    correction = "Only desktop MVP; exclude new collaboration infrastructure."
    session = complete_demo(client, correction)
    assert session["corrections"] == correction
    assert session["selected_opportunity_id"]
    assert correction in session["prd_markdown"]
    assert session["calls_used"] == 0
    assert session["review"]["requirements_count"] > 0
    assert "assumption" in session["prd_markdown"].lower()
    assert "open questions" in session["prd_markdown"].lower()
    edited = session["prd_markdown"] + "\n\n## Editor note\nA user-authored acceptance detail.\n"
    response = client.patch(f"/api/sessions/{session['id']}/prd", json={"markdown": edited})
    assert response.status_code == 200, response.text
    assert response.json()["prd_markdown"] == edited
    md = client.get(f"/api/sessions/{session['id']}/export?format=md")
    assert md.status_code == 200
    assert md.text == edited
    assert "attachment" in md.headers["content-disposition"]
    docx = client.get(f"/api/sessions/{session['id']}/export?format=docx")
    assert docx.status_code == 200
    assert "wordprocessingml.document" in docx.headers["content-type"]
    with zipfile.ZipFile(BytesIO(docx.content)) as archive:
        xml = archive.read("word/document.xml").decode()
        assert "A user-authored acceptance detail." in xml
        relationships = archive.read("word/_rels/document.xml.rels").decode()
        assert "github.com/excalidraw/excalidraw/issues/" in relationships
    repeated = client.post(f"/api/sessions/{session['id']}/approve", json={"opportunity_id": session["selected_opportunity_id"]})
    assert repeated.status_code in (400, 409)


def test_uploaded_feedback_and_markdown_edits_are_rechecked(client):
    upload = client.post("/api/sessions/upload", files={"file": ("feedback.csv", b"text,source_url\nExport fails,https://example.com/1\n", "text/csv")}, data={"mode": "demo", "context": "{}"})
    assert upload.status_code in (200, 201), upload.text
    session = upload.json()
    assert session["feedback"][0]["source_kind"] == "uploaded_feedback"
    client.post(f"/api/sessions/{session['id']}/analyze")
    session = settled(client, session["id"])
    client.post(f"/api/sessions/{session['id']}/approve", json={"opportunity_id": session["opportunities"][0]["id"]})
    session = settled(client, session["id"])
    assert session["status"] == "complete"
    altered = "# Edited PRD\n\n## Requirements\n- R1: Invented reference [EX-999999].\n"
    response = client.patch(f"/api/sessions/{session['id']}/prd", json={"markdown": altered})
    assert response.status_code == 409  # Renewed approval is required for changed requirements.
    response = client.patch(f"/api/sessions/{session['id']}/prd", json={"markdown": altered,"scope_approved":True})
    assert response.status_code == 200
    assert response.json()["review"]["issues"]


def test_upload_invalid_data_returns_actionable_error(client):
    response = client.post("/api/sessions/upload", files={"file": ("bad.csv", b"wrong\nvalue", "text/csv")}, data={"mode": "demo", "context": "{}"})
    assert response.status_code in (400, 422)
    assert "text" in response.text.lower()


def test_no_key_does_not_silently_fall_back_to_demo(client):
    response = client.post("/api/sessions/demo", json={"mode": "gemini"})
    if response.status_code in (200, 201):
        session = response.json()
        client.post(f"/api/sessions/{session['id']}/analyze")
        session = settled(client, session["id"])
        assert session["status"] in ("error", "paused")
        assert session["mode"] == "gemini"
        assert session["error"]
    else:
        assert response.status_code in (400, 409, 422, 503)
        assert "Gemini" in response.text or "key" in response.text.lower()


def test_missing_session_and_invalid_export_format(client):
    assert client.get("/api/sessions/nonexistent").status_code == 404
    session = complete_demo(client)
    assert client.get(f"/api/sessions/{session['id']}/export?format=exe").status_code in (400, 422)


def test_approval_checkpoint_survives_application_restart(tmp_path, monkeypatch):
    from app.main import create_app
    from fastapi.testclient import TestClient
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with TestClient(create_app(data_dir=tmp_path)) as first:
        session = analyze_demo(first)
    with TestClient(create_app(data_dir=tmp_path)) as second:
        second.cookies.update(first.cookies)  # Same visitor reconnecting after server restart.
        recovered = second.get(f"/api/sessions/{session['id']}").json()
        assert recovered["status"] == "awaiting_approval"
        response = second.post(f"/api/sessions/{session['id']}/approve", json={"opportunity_id": recovered["opportunities"][0]["id"], "corrections": "Persistent approval check."})
        assert response.status_code in (200, 202), response.text
        result = settled(second, session["id"])
        assert result["status"] == "complete"
        assert "Persistent approval check." in result["prd_markdown"]
