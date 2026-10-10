
from flask import Blueprint, jsonify, request

from app.services.project_service import (
    create_project,
    get_all_projects,
    get_project_by_id,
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