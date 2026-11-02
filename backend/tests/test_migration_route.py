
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


def test_generate_fix_automatically_loads_uploaded_source(
    client, project_id, tmp_path, monkeypatch
):
    """Load an affected file from the uploaded project automatically."""

    from app.routes import migration

    source_root = tmp_path / "uploaded_project"
    source_file = source_root / "lib" / "services" / "user_service.dart"
    source_file.parent.mkdir(parents=True)

    original_code = 'final response = client.get("/users");'
    source_file.write_text(original_code, encoding="utf-8")

    project = {
        "source": {
            "source_path": str(source_root),
        }
    }

    monkeypatch.setattr(
        migration,
        "get_project_by_id",
        lambda requested_id: project if requested_id == project_id else None,
    )

    api_change = {
        "changes": [
            {
                "type": "breaking",
                "severity": "high",
                "path": "/users",
                "method": "get",
                "message": "User response schema changed",
            }
        ]
    }

    def fake_generate_fix(self, api_change, source_code):
        assert source_code == original_code
        return 'final response = client.get("/users");'

    def fake_verify(self, api_change, original_code, fixed_code):
        assert original_code == (
            'final response = client.get("/users");'
        )
        return "VERIFIED\nThe proposed code was reviewed."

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
        json={
            "api_change": api_change,
            "file_path": "lib/services/user_service.dart",
        },
    )


    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["file_path"] == (
        "lib/services/user_service.dart"
    )
    assert response.json["original_code"] == original_code
    assert response.json["verification"]["verdict"] == "VERIFIED"


def test_generate_fix_rejects_source_path_traversal(
    client, project_id, tmp_path, monkeypatch
):
    """Reject attempts to load files outside the uploaded project."""

    from app.routes import migration

    source_root = tmp_path / "uploaded_project"
    source_root.mkdir()

    project = {
        "source": {
            "source_path": str(source_root),
        }
    }

    monkeypatch.setattr(
        migration,
        "get_project_by_id",
        lambda requested_id: project if requested_id == project_id else None,
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json={
            "api_change": {
                "changes": [
                    {
                        "path": "/users",
                        "method": "get",
                    }
                ]
            },
            "file_path": "../outside.dart",
        },
    )

    assert response.status_code == 400
    assert response.json["success"] is False
    assert "path traversal" in response.json["error"].lower()


def test_generate_fix_rejects_unaffected_source_file(
    client, project_id, tmp_path, monkeypatch
):
    """Reject a valid source file that is not an affected candidate."""

    from app.routes import migration

    source_root = tmp_path / "uploaded_project"
    source_root.mkdir()

    source_file = source_root / "unrelated.dart"
    source_file.write_text(
        'final value = 100;',
        encoding="utf-8",
    )

    project = {
        "source": {
            "source_path": str(source_root),
        }
    }

    monkeypatch.setattr(
        migration,
        "get_project_by_id",
        lambda requested_id: project if requested_id == project_id else None,
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json={
            "api_change": {
                "changes": [
                    {
                        "path": "/users",
                        "method": "get",
                    }
                ]
            },
            "file_path": "unrelated.dart",
        },
    )

    assert response.status_code == 400
    assert response.json["success"] is False
    assert "not identified as an affected candidate" in (
        response.json["error"]
    )

def test_generate_fix_rejects_missing_source_directory(
    client, project_id, tmp_path, monkeypatch
):
    """Return a client error when the uploaded source directory is missing."""

    from app.routes import migration

    missing_source_root = tmp_path / "deleted_uploaded_project"

    project = {
        "source": {
            "source_path": str(missing_source_root),
        }
    }

    monkeypatch.setattr(
        migration,
        "get_project_by_id",
        lambda requested_id: project if requested_id == project_id else None,
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json={
            "api_change": {
                "changes": [
                    {
                        "path": "/users",
                        "method": "get",
                    }
                ]
            },
            "file_path": "lib/services/user_service.dart",
        },
    )

    assert response.status_code == 400
    assert response.json["success"] is False
    assert "source project directory is unavailable" in (
        response.json["error"].lower()
    )


def test_generate_fix_rejects_unsupported_source_extension(
    client, project_id, tmp_path, monkeypatch
):
    """Reject files whose extensions are not supported."""

    from app.routes import migration

    source_root = tmp_path / "uploaded_project"
    source_root.mkdir()

    source_file = source_root / "users.txt"
    source_file.write_text(
        'client.get("/users");',
        encoding="utf-8",
    )

    project = {
        "source": {
            "source_path": str(source_root),
        }
    }

    monkeypatch.setattr(
        migration,
        "get_project_by_id",
        lambda requested_id: project if requested_id == project_id else None,
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json={
            "api_change": {
                "changes": [
                    {"path": "/users", "method": "get"}
                ]
            },
            "file_path": "users.txt",
        },
    )

    assert response.status_code == 400
    assert response.json["success"] is False
    assert "file type is not supported" in response.json["error"].lower()


def test_generate_fix_rejects_source_file_over_1mb(
    client, project_id, tmp_path, monkeypatch
):
    """Reject affected source files larger than the configured limit."""

    from app.routes import migration

    source_root = tmp_path / "uploaded_project"
    source_root.mkdir()

    source_file = source_root / "users.dart"
    source_code = (
        'final response = client.get("/users");\n'
        + (" " * (1024 * 1024))
    )
    source_file.write_text(source_code, encoding="utf-8")

    project = {
        "source": {
            "source_path": str(source_root),
        }
    }

    monkeypatch.setattr(
        migration,
        "get_project_by_id",
        lambda requested_id: project if requested_id == project_id else None,
    )

    response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json={
            "api_change": {
                "changes": [
                    {"path": "/users", "method": "get"}
                ]
            },
            "file_path": "users.dart",
        },
    )

    assert response.status_code == 400
    assert response.json["success"] is False
    assert "exceeds the 1 mb limit" in response.json["error"].lower()
