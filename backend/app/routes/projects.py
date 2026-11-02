
from flask import Blueprint, jsonify, request

from app.services.project_service import (
    create_project,
    get_all_projects,
    get_project_by_id,
    get_project_comparisons,
    get_project_comparison,
    save_project_source,
)

from app.services.project_detector import detect_project_technologies
from app.services.source_upload_service import (
    SourceUploadError,
    save_project_zip,
)

projects_bp = Blueprint("projects", __name__)


@projects_bp.post("/projects")
def register_project():
    """Register a new project."""
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Request body must be a valid JSON object.",
        }), 400

    name = data.get("name")

    if not isinstance(name, str) or not name.strip():
        return jsonify({
            "success": False,
            "error": "Project name is required.",
        }), 400

    description = data.get("description", "")
    repository_url = data.get("repository_url", "")

    if not isinstance(description, str):
        return jsonify({
            "success": False,
            "error": "Description must be a string.",
        }), 400

    if not isinstance(repository_url, str):
        return jsonify({
            "success": False,
            "error": "Repository URL must be a string.",
        }), 400

    try:
        project = create_project(name, description, repository_url)
    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not save the project. Please try again.",
        }), 500

    return jsonify({
        "success": True,
        "message": "Project registered successfully.",
        "project": project,
    }), 201


@projects_bp.get("/projects")
def list_projects():
    """Return all registered projects."""
    try:
        projects = get_all_projects()
    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not read project storage.",
        }), 500

    return jsonify({
        "success": True,
        "count": len(projects),
        "projects": projects,
    }), 200


@projects_bp.get("/projects/<project_id>")
def get_project(project_id):
    """Return one project by ID."""
    try:
        project = get_project_by_id(project_id)
    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not read project storage.",
        }), 500

    if project is None:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    return jsonify({
        "success": True,
        "project": project,
    }), 200


@projects_bp.route("/projects/<project_id>/source", methods=["POST"])
def upload_project_source(project_id):
    """Upload and extract a supported frontend project ZIP."""
    try:
        project = get_project_by_id(project_id)
    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not read project storage.",
        }), 500

    if not project:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    uploaded_file = request.files.get("file")

    if not uploaded_file or not uploaded_file.filename:
        return jsonify({
            "success": False,
            "error": "Please select a ZIP file using the 'file' field.",
        }), 400

    try:
        result = save_project_zip(project_id, uploaded_file)

        detection = detect_project_technologies(
            result["source_path"]
        )

        metadata = {
            "type": "zip",
            "source_path": result["source_path"],
            "dart_file_count": result["dart_file_count"],
            "source_file_count": detection["source_file_count"],
            "detected_technologies": detection[
                "detected_technologies"
            ],
        }

        saved_project = save_project_source(project_id, metadata)

        if saved_project is None:
            return jsonify({
                "success": False,
                "error": "Could not save project source metadata.",
            }), 500

        return jsonify({
            "success": True,
            "message": "Project source uploaded successfully.",
            "project_id": project_id,
            "source_type": "zip",
            "source_file_count": detection["source_file_count"],
            "dart_file_count": result["dart_file_count"],
            "detected_technologies": detection[
                "detected_technologies"
            ],
        }), 201

    except SourceUploadError as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 400

    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not process or save the uploaded project.",
        }), 500


@projects_bp.get("/projects/<project_id>/comparisons")
def list_project_comparisons(project_id):
    """Return comparison history for one project."""

    try:
        comparisons = get_project_comparisons(project_id)
    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not read comparison history.",
        }), 500

    if comparisons is None:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    comparisons = sorted(
        comparisons,
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    history = []

    for comparison in comparisons:
        history.append({
            "comparison_id": comparison.get("comparison_id"),
            "project_id": comparison.get("project_id"),
            "created_at": comparison.get("created_at"),
            "total_changes": comparison.get("total_changes", 0),
            "breaking_changes": comparison.get("breaking_changes", 0),
            "potentially_breaking_changes": comparison.get(
                "potentially_breaking_changes", 0
            ),
            "non_breaking_changes": comparison.get(
                "non_breaking_changes", 0
            ),
        })

    return jsonify({
        "success": True,
        "project_id": project_id,
        "count": len(history),
        "comparisons": history,
    }), 200


@projects_bp.get("/projects/<project_id>/comparisons/<comparison_id>")
def get_project_comparison_details(project_id, comparison_id):
    """Return complete details of one saved comparison."""

    try:
        comparison = get_project_comparison(
            project_id,
            comparison_id,
        )
    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not read comparison details.",
        }), 500

    if comparison is None:
        return jsonify({
            "success": False,
            "error": "Project or comparison not found.",
        }), 404

    return jsonify({
        "success": True,
        "comparison": comparison,
    }), 200
