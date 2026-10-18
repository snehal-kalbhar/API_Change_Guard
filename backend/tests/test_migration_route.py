
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import pytest

from app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create a test client with isolated project storage."""

    from app.services import project_service

    monkeypatch.setattr(
        project_service,
        "DATA_FILE",
        tmp_path / "projects.json",
    )

    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def project_id(client):
    """Create a project for migration route tests."""

    response = client.post(
        "/api/projects",
        json={
            "name": "Migration Test Project",
            "description": "Testing proposed code fixes",
            "repository_url": "",
        },
    )

    assert response.status_code == 201
    return response.json["project"]["id"]


@pytest.fixture
def valid_payload():
    return {
        "api_change": {
            "changes": [
                {
                    "type": "field_removed",
                    "field": "username",
                }
            ]
        },
        "source_code": 'final username = json["username"];',
    }


def test_generate_fix_returns_proposal_and_verification(
    client, project_id, valid_payload, monkeypatch
):
    """Return generated code and the verification verdict."""

    from app.routes import migration

    def fake_generate_fix(self, api_change, source_code):
        assert api_change == valid_payload["api_change"]
        assert source_code == valid_payload["source_code"]
        return 'final username = json["name"];'

    def fake_verify(self, api_change, original_code, fixed_code):
        assert original_code == valid_payload["source_code"]
        assert fixed_code == 'final username = json["name"];'
        return "VERIFIED\nThe proposed field update addresses the change."

    monkeypatch.setattr(
        migration.MigrationAgent,
        "generate_fix",
        fake_generate_fix,
    )
    monkeypatch.setattr(
        migration.VerificationAgent,
        "verify",
        fake_verify,
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json=valid_payload,
    )
    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["proposed_code"] == (
        'final username = json["name"];'
    )
    assert response.json["verification"]["verdict"] == "VERIFIED"
    assert response.json["original_code_modified"] is False
    assert "explanation" in response.json["verification"]
    assert response.json["validation"]["status"] == "not_run"
    assert "have not been run" in response.json["validation"]["message"]
    assert "Review and test the code before using it." in response.json["message"]

def test_generate_fix_rejects_invalid_json(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        data="not-json",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json["success"] is False


def test_generate_fix_requires_api_changes(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json={
            "api_change": {},
            "source_code": "final value = 1;",
        },
    )

    assert response.status_code == 400
    assert "'api_change' must contain a 'changes' list." in (
        response.json["error"]
    )


def test_generate_fix_rejects_empty_source_code(
    client, project_id, valid_payload
):
    payload = {
        **valid_payload,
        "source_code": "   ",
    }

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json=payload,
    )

    assert response.status_code == 400
    assert response.json["success"] is False


def test_generate_fix_returns_error_when_generation_fails(
    client, project_id, valid_payload, monkeypatch
):
    from app.routes import migration

    def fail_generation(self, api_change, source_code):
        raise RuntimeError("Simulated AI service failure")

    monkeypatch.setattr(
        migration.MigrationAgent,
        "generate_fix",
        fail_generation,
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json=valid_payload,
    )

    assert response.status_code == 502
    assert response.json["success"] is False


def test_generate_fix_rejects_empty_ai_proposal(
    client, project_id, valid_payload, monkeypatch
):
    from app.routes import migration

    monkeypatch.setattr(
        migration.MigrationAgent,
        "generate_fix",
        lambda self, api_change, source_code: "",
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json=valid_payload,
    )

    assert response.status_code == 502
    assert response.json["success"] is False


def test_generate_fix_rejects_invalid_verification_response(
    client, project_id, valid_payload, monkeypatch
):
    from app.routes import migration

    monkeypatch.setattr(
        migration.MigrationAgent,
        "generate_fix",
        lambda self, api_change, source_code: "proposed code",
    )
    monkeypatch.setattr(
        migration.VerificationAgent,
        "verify",
        lambda self, api_change, original_code, fixed_code: (
            "UNCERTAIN\nCould not verify the proposal."
        ),
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json=valid_payload,
    )

    assert response.status_code == 200
    assert response.json["verification"]["verdict"] == "REJECTED"
