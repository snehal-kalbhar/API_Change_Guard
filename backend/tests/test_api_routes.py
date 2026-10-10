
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

    test_data_file = tmp_path / "projects.json"
    monkeypatch.setattr(project_service, "DATA_FILE", test_data_file)

    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    """Health endpoint should return a successful response."""

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["status"] == "running"


def test_project_registration(client):
    """A valid project should be registered successfully."""

    response = client.post(
        "/api/projects",
        json={
            "name": "Test Project",
            "description": "Testing registration",
            "repository_url": ""
        }
    )

    assert response.status_code == 201
    assert response.json["success"] is True
    assert response.json["project"]["name"] == "Test Project"
    assert response.json["project"]["baseline"] is None
    assert response.json["project"]["id"]


def test_project_registration_rejects_empty_name(client):
    """An empty project name should be rejected."""

    response = client.post(
        "/api/projects",
        json={
            "name": "",
            "description": "Invalid project",
            "repository_url": ""
        }
    )

    assert response.status_code == 400
    assert response.json["success"] is False


def test_unknown_project_returns_404(client):
    """Uploading a baseline to an unknown project should return 404."""

    response = client.post(
        "/api/projects/unknown-project-id/baseline"
    )

    assert response.status_code == 404
    assert response.json["success"] is False
