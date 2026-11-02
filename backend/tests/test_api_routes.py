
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
    """Comparison should analyze the uploaded frontend source directory."""
    import zipfile

    from app.routes import specifications
    from app.services import source_upload_service

    monkeypatch.setattr(
        source_upload_service,
        "WORKSPACE",
        tmp_path / "source_projects",
    )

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

    source_zip = BytesIO()
    with zipfile.ZipFile(source_zip, "w") as archive:
        archive.writestr(
            "lib/api_client.dart",
            'client.get("/users");\n',
        )
    source_zip.seek(0)

    upload_response = client.post(
        f"/api/projects/{project_id}/source",
        data={"file": (source_zip, "frontend.zip")},
        content_type="multipart/form-data",
    )
    assert upload_response.status_code == 201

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

    saved_project_response = client.get(
        f"/api/projects/{project_id}"
    )
    assert saved_project_response.status_code == 200

    expected_path = Path(
        saved_project_response.json["project"]["source"]["source_path"]
    ).resolve()

    assert Path(captured["frontend_path"]).is_absolute()
    assert Path(captured["frontend_path"]).resolve() == expected_path
        # Verify that the comparison was saved with its metadata.
    comparison_id = compare_response.json["comparison_id"]
    created_at = compare_response.json["created_at"]

    assert comparison_id
    assert created_at

    saved_project = saved_project_response.json["project"]
    comparisons = saved_project.get("comparisons", [])

    assert len(comparisons) == 1
    assert comparisons[0]["comparison_id"] == comparison_id
    assert comparisons[0]["created_at"] == created_at
    assert "change_report" in comparisons[0]
    assert "impact_analysis" in comparisons[0]

    # Verify persistence by creating another Flask app instance.
    from app.services import project_service

    restarted_app = create_app()
    restarted_app.config["TESTING"] = True

    with restarted_app.test_client() as restarted_client:
        restarted_response = restarted_client.get(
            f"/api/projects/{project_id}"
        )

    assert restarted_response.status_code == 200

    restarted_project = restarted_response.json["project"]
    restarted_comparisons = restarted_project.get("comparisons", [])

    assert len(restarted_comparisons) == 1
    assert restarted_comparisons[0]["comparison_id"] == comparison_id


def test_upload_javascript_project_returns_detected_technology(
    client, tmp_path, monkeypatch
):
    """ZIP upload should return detected technology and source-file count."""
    import zipfile

    from app.services import source_upload_service

    monkeypatch.setattr(
        source_upload_service,
        "WORKSPACE",
        tmp_path / "source_projects",
    )

    project_response = client.post(
        "/api/projects",
        json={
            "name": "JavaScript Upload Test",
            "description": "Test technology detection",
            "repository_url": "",
        },
    )

    assert project_response.status_code == 201
    project_id = project_response.json["project"]["id"]

    zip_buffer = BytesIO()

    with zipfile.ZipFile(zip_buffer, "w") as archive:
        archive.writestr("package.json", '{"name": "test-app"}')
        archive.writestr(
            "src/App.jsx",
            "export default function App() { return null; }",
        )

    zip_buffer.seek(0)

    response = client.post(
        f"/api/projects/{project_id}/source",
        data={
            "file": (
                zip_buffer,
                "javascript-project.zip",
            )
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 201
    assert response.json["success"] is True
    assert response.json["source_file_count"] == 1
    assert response.json["dart_file_count"] == 0
    assert "javascript" in response.json["detected_technologies"]

    saved_project = client.get(
        f"/api/projects/{project_id}"
    )

    assert saved_project.status_code == 200
    assert saved_project.json["project"]["source"]["source_file_count"] == 1
    assert (
        "javascript"
        in saved_project.json["project"]["source"]["detected_technologies"]
    )


def test_upload_python_project_returns_detected_technology(
    client, tmp_path, monkeypatch
):
    """ZIP upload should also support Python projects."""
    import zipfile

    from app.services import source_upload_service

    monkeypatch.setattr(
        source_upload_service,
        "WORKSPACE",
        tmp_path / "source_projects",
    )

    project_response = client.post(
        "/api/projects",
        json={
            "name": "Python Upload Test",
            "description": "Test Python technology detection",
            "repository_url": "",
        },
    )

    assert project_response.status_code == 201
    project_id = project_response.json["project"]["id"]
    import zipfile

    from app.services import source_upload_service

    monkeypatch.setattr(
        source_upload_service,
        "WORKSPACE",
        tmp_path / "source_projects",
    )

    source_zip = BytesIO()

    with zipfile.ZipFile(source_zip, "w") as archive:
        archive.writestr(
            "lib/api_client.dart",
            'client.get("/users");\n',
        )

    source_zip.seek(0)

    upload_response = client.post(
        f"/api/projects/{project_id}/source",
        data={
            "file": (source_zip, "frontend.zip"),
        },
        content_type="multipart/form-data",
    )

    assert upload_response.status_code == 201

    zip_buffer = BytesIO()

    with zipfile.ZipFile(zip_buffer, "w") as archive:
        archive.writestr("requirements.txt", "flask\n")
        archive.writestr("app.py", "def main():\n    pass\n")

    zip_buffer.seek(0)

    response = client.post(
        f"/api/projects/{project_id}/source",
        data={
            "file": (
                zip_buffer,
                "python-project.zip",
            )
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 201
    assert response.json["success"] is True
    assert response.json["source_file_count"] == 1
    assert "python" in response.json["detected_technologies"]

def test_project_comparison_history_endpoint(client):
    """History endpoint should return saved comparison summaries."""

    from app.services.project_service import save_project_comparison

    project_response = client.post(
        "/api/projects",
        json={
            "name": "Comparison History Test",
            "description": "Test comparison history",
            "repository_url": "",
        },
    )

    assert project_response.status_code == 201
    project_id = project_response.json["project"]["id"]

    comparison = {
        "comparison_id": "comparison-history-001",
        "project_id": project_id,
        "created_at": "2026-11-02T12:00:00Z",
        "total_changes": 5,
        "breaking_changes": 3,
        "potentially_breaking_changes": 1,
        "non_breaking_changes": 1,
        "change_report": {"changes": ["sample change"]},
        "impact_analysis": {"status": "completed"},
    }

    save_project_comparison(project_id, comparison)

    response = client.get(
        f"/api/projects/{project_id}/comparisons"
    )

    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["project_id"] == project_id
    assert response.json["count"] == 1

    history_item = response.json["comparisons"][0]

    assert history_item["comparison_id"] == "comparison-history-001"
    assert history_item["total_changes"] == 5
    assert history_item["breaking_changes"] == 3
    assert history_item["potentially_breaking_changes"] == 1
    assert history_item["non_breaking_changes"] == 1


def test_project_comparison_details_endpoint(client):
    """Details endpoint should return the complete saved comparison."""

    from app.services.project_service import save_project_comparison

    project_response = client.post(
        "/api/projects",
        json={
            "name": "Comparison Details Test",
            "description": "Test comparison details",
            "repository_url": "",
        },
    )

    assert project_response.status_code == 201
    project_id = project_response.json["project"]["id"]
    comparison_id = "comparison-details-001"

    comparison = {
        "comparison_id": comparison_id,
        "project_id": project_id,
        "created_at": "2026-11-02T12:00:00Z",
        "total_changes": 5,
        "breaking_changes": 3,
        "potentially_breaking_changes": 1,
        "non_breaking_changes": 1,
        "change_report": {"changes": ["sample change"]},
        "impact_analysis": {"status": "completed"},
    }

    save_project_comparison(project_id, comparison)

    response = client.get(
        f"/api/projects/{project_id}/comparisons/{comparison_id}"
    )

    assert response.status_code == 200
    assert response.json["success"] is True

    saved_comparison = response.json["comparison"]

    assert saved_comparison["comparison_id"] == comparison_id
    assert saved_comparison["project_id"] == project_id
    assert saved_comparison["change_report"] == comparison["change_report"]
    assert saved_comparison["impact_analysis"] == comparison["impact_analysis"]
