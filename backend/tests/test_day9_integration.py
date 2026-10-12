import sys
from io import BytesIO
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Use isolated project storage for the integration test."""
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


def test_api_change_to_fix_proposal_workflow(
    client, monkeypatch
):
    """Exercise project, baseline, comparison, fix, and verification."""

    from app.routes import migration, specifications

    # 1. Register a project.
    project_response = client.post(
        "/api/projects",
        json={
            "name": "Day 9 Integration Test",
            "description": "End-to-end backend test",
            "repository_url": "",
        },
    )

    assert project_response.status_code == 201
    project_id = project_response.json["project"]["id"]

    # 2. Upload the original OpenAPI baseline.
    baseline_spec = b"""
openapi: 3.0.3
info:
  title: Integration Test API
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
        data={
            "file": (BytesIO(baseline_spec), "baseline.yaml")
        },
        content_type="multipart/form-data",
    )

    assert baseline_response.status_code == 201

    # 3. Compare an updated specification.
    # Mock impact analysis so this test does not need a real AI service.
    class FakeImpactAnalysisService:
        def analyze(self, frontend_path, api_change):
            assert Path(frontend_path).is_absolute()
            assert isinstance(api_change, dict)
            assert isinstance(api_change.get("changes"), list)

            return {
                "ai_status": "skipped",
                "ai_analysis": "Integration test analysis",
                "frontend_analysis": {
                    "affected_files": [],
                    "affected_files_count": 0,
                },
            }

    monkeypatch.setattr(
        specifications,
        "ImpactAnalysisService",
        FakeImpactAnalysisService,
    )

    updated_spec = b"""
openapi: 3.0.3
info:
  title: Integration Test API
  version: 2.0.0
paths:
  /orders:
    get:
      responses:
        "200":
          description: Success
"""

    compare_response = client.post(
        f"/api/projects/{project_id}/compare",
        data={
            "file": (BytesIO(updated_spec), "updated.yaml")
        },
        content_type="multipart/form-data",
    )

    assert compare_response.status_code == 200
    compare_data = compare_response.json

    assert compare_data["success"] is True
    assert compare_data["project_id"] == project_id
    assert compare_data["baseline_version"] == "3.0.3"
    assert compare_data["new_spec_version"] == "3.0.3"
    assert "report" in compare_data
    assert "impact_analysis" in compare_data

    # 4. Mock fix generation and verification.
    # The test must not depend on a running Ollama service.
    original_code = 'client.get("/users")'
    proposed_code = 'client.get("/orders")'

    class FakeMigrationAgent:
        def generate_fix(self, api_change, source_code):
            assert isinstance(api_change, dict)
            assert isinstance(api_change.get("changes"), list)
            assert source_code == original_code
            return proposed_code

    class FakeVerificationAgent:
        def verify(self, api_change, original_code, fixed_code):
            assert isinstance(api_change, dict)
            assert original_code == 'client.get("/users")'
            assert fixed_code == 'client.get("/orders")'
            return "VERIFIED\nThe proposed change was reviewed."

    monkeypatch.setattr(
        migration,
        "MigrationAgent",
        FakeMigrationAgent,
    )
    monkeypatch.setattr(
        migration,
        "VerificationAgent",
        FakeVerificationAgent,
    )

    # 5. Request a fix proposal for the API change.
    fix_response = client.post(
        f"/api/projects/{project_id}/generate-fix",
        json={
            "api_change": compare_data["report"],
            "source_code": original_code,
        },
    )

    assert fix_response.status_code == 200
    fix_data = fix_response.json

    assert fix_data["success"] is True
    assert fix_data["project_id"] == project_id
    assert fix_data["proposed_code"] == proposed_code
    assert fix_data["verification"]["verdict"] == "VERIFIED"
    assert "reviewed" in fix_data["verification"]["explanation"]
    assert fix_data["original_code_modified"] is False
