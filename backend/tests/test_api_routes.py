
import sys
from pathlib import Path
from io import BytesIO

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


def test_compare_uses_absolute_frontend_path(client, tmp_path, monkeypatch):
    """Comparison should pass an absolute Flutter source path to impact analysis."""

    from app.routes import specifications

    project_response = client.post(
        "/api/projects",
        json={
            "name": "Path Test Project",
            "description": "Test absolute frontend path",
            "repository_url": "",
        },
    )

    assert project_response.status_code == 201
    project_id = project_response.json["project"]["id"]

    baseline_spec = b"""
openapi: 3.0.3
info:
  title: Path Test API
  version: 1.0.0
paths:
  /users:
    get:
      responses:
        "200":
          description: Success
"""

    baseline_response = client.post(
        f"/api/projects/{project_id}/baseline",
        data={"file": (BytesIO(baseline_spec), "baseline.yaml")},
        content_type="multipart/form-data",
    )

    assert baseline_response.status_code == 201

    captured = {}

    class FakeImpactAnalysisService:
        def analyze(self, frontend_path, api_change):
            captured["frontend_path"] = frontend_path
            return {"status": "completed"}

    monkeypatch.setattr(
        specifications,
        "ImpactAnalysisService",
        FakeImpactAnalysisService,
    )

    changed_spec = b"""
openapi: 3.0.3
info:
  title: Path Test API
  version: 1.0.0
paths:
  /users:
    get:
      responses:
        "200":
          description: Success
  /orders:
    get:
      responses:
        "200":
          description: Success
"""

    compare_response = client.post(
        f"/api/projects/{project_id}/compare",
        data={"file": (BytesIO(changed_spec), "updated.yaml")},
        content_type="multipart/form-data",
    )

    assert compare_response.status_code == 200
    assert compare_response.json["success"] is True
    assert Path(captured["frontend_path"]).is_absolute()
    assert Path(captured["frontend_path"]) == (
        Path(specifications.__file__).resolve().parents[3]
        / "frontend"
        / "lib"
    )
