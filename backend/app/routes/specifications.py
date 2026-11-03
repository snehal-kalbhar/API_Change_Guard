
from pathlib import Path

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from app.services.project_service import (
    get_project_by_id,
    save_project_baseline,
    save_project_comparison,
)

from app.services.spec_service import (
    create_baseline,
    parse_openapi_file,
)

from app.services.change_detection_service import detect_api_changes
from app.services.impact_analysis_service import ImpactAnalysisService


specifications_bp = Blueprint("specifications", __name__)

ALLOWED_EXTENSIONS = {".json", ".yaml", ".yml"}
MAX_FILE_SIZE = 2 * 1024 * 1024  # 2 MB


@specifications_bp.post("/projects/<project_id>/baseline")
def upload_baseline(project_id):
    """Validate and save the initial API baseline."""

    project = get_project_by_id(project_id)

    if project is None:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    if project.get("baseline") is not None:
        return jsonify({
            "success": False,
            "error": "This project already has a baseline.",
        }), 409

    uploaded_file = request.files.get("file")

    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({
            "success": False,
            "error": "Please upload a file using the 'file' field.",
        }), 400

    filename = secure_filename(uploaded_file.filename)

    if not filename:
        return jsonify({
            "success": False,
            "error": "Invalid filename.",
        }), 400

    extension = (
        "." + filename.rsplit(".", 1)[-1].lower()
        if "." in filename else ""
    )

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "success": False,
            "error": "Only .json, .yaml, and .yml files are supported.",
        }), 400

    file_bytes = uploaded_file.stream.read(MAX_FILE_SIZE + 1)

    if not file_bytes:
        return jsonify({
            "success": False,
            "error": "The uploaded file is empty.",
        }), 400

    if len(file_bytes) > MAX_FILE_SIZE:
        return jsonify({
            "success": False,
            "error": "File exceeds the 2 MB limit.",
        }), 413

    try:
        spec = parse_openapi_file(file_bytes)
        baseline = create_baseline(project, spec, filename)
        saved_project = save_project_baseline(project_id, baseline)

    except ValueError as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 400

    except FileExistsError:
        return jsonify({
            "success": False,
            "error": "This project already has a baseline.",
        }), 409

    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not save the baseline.",
        }), 500

    if saved_project is None:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    return jsonify({
        "success": True,
        "message": "OpenAPI baseline uploaded and validated successfully.",
        "project_id": project_id,
        "baseline": {
            "filename": baseline["filename"],
            "version": baseline["version"],
            "created_at": baseline["created_at"],
        },
    }), 201


@specifications_bp.post("/projects/<project_id>/compare")
def compare_api_specification(project_id):
    """Compare a new OpenAPI specification with the saved baseline."""

    project = get_project_by_id(project_id)

    if project is None:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    baseline = project.get("baseline")

    if baseline is None:
        return jsonify({
            "success": False,
            "error": "No API baseline exists for this project.",
        }), 409

    uploaded_file = request.files.get("file")

    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({
            "success": False,
            "error": "Please upload a new OpenAPI file using the 'file' field.",
        }), 400

    filename = secure_filename(uploaded_file.filename)

    if not filename:
        return jsonify({
            "success": False,
            "error": "Invalid filename.",
        }), 400

    extension = (
        "." + filename.rsplit(".", 1)[-1].lower()
        if "." in filename else ""
    )

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "success": False,
            "error": "Only .json, .yaml, and .yml files are supported.",
        }), 400

    file_bytes = uploaded_file.stream.read(MAX_FILE_SIZE + 1)

    if not file_bytes:
        return jsonify({
            "success": False,
            "error": "The uploaded file is empty.",
        }), 400

    if len(file_bytes) > MAX_FILE_SIZE:
        return jsonify({
            "success": False,
            "error": "File exceeds the 2 MB limit.",
        }), 413

    try:
        new_spec = parse_openapi_file(file_bytes)

        report = detect_api_changes(
            baseline["spec"],
            new_spec,
        )

    except ValueError as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 400

    # Analyze the uploaded frontend source project.
    source_metadata = project.get("source")

    frontend_path = (
        source_metadata.get("source_path")
        if isinstance(source_metadata, dict)
        else None
    )

    if not frontend_path or not Path(frontend_path).is_dir():
        impact_result = {
            "status": "unavailable",
            "message": (
                "Upload a frontend project ZIP before running impact analysis, "
                "or re-upload it if its extracted source directory is missing."
            ),
        }

    else:
        try:
            service = ImpactAnalysisService()

            impact_result = service.analyze(
                frontend_path=frontend_path,
                api_change=report,
            )

        except ValueError as exc:
            impact_result = {
                "status": "unavailable",
                "message": str(exc),
            }

        except Exception:
            impact_result = {
                "status": "unavailable",
                "message": (
                    "Frontend impact analysis could not be completed."
                ),
            }

    # Save the comparison so migration/Fix Preview can retrieve it.
    try:
        comparison = save_project_comparison(
            project_id,
            report,
        )

    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "error": "Could not save API comparison.",
        }), 500

    if comparison is None:
        return jsonify({
            "success": False,
            "error": "Project not found while saving comparison.",
        }), 404

    return jsonify({
        "success": True,
        "project_id": project_id,
        "baseline_version": baseline["version"],
        "new_spec_version": (
            new_spec.get("info", {}).get("version")
            or new_spec.get("openapi")
            or new_spec.get("swagger")
        ),
        "report": report,
        "impact_analysis": impact_result,
    }), 200


@specifications_bp.post("/projects/<project_id>/impact-analysis")
def analyze_frontend_impact(project_id):
    """Analyze frontend files against API changes supplied by the client."""

    project = get_project_by_id(project_id)

    if project is None:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Send a valid JSON request body.",
        }), 400

    api_changes = data.get("api_changes")
    frontend_path = data.get("frontend_path", "frontend")

    if not isinstance(api_changes, dict):
        return jsonify({
            "success": False,
            "error": "'api_changes' must be a JSON object.",
        }), 400

    if not isinstance(api_changes.get("changes"), list):
        return jsonify({
            "success": False,
            "error": "'api_changes' must contain a 'changes' list.",
        }), 400

    if not isinstance(frontend_path, str) or not frontend_path.strip():
        return jsonify({
            "success": False,
            "error": "'frontend_path' must be a non-empty string.",
        }), 400

    try:
        service = ImpactAnalysisService()

        result = service.analyze(
            frontend_path=frontend_path,
            api_change=api_changes,
        )

    except ValueError as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 400

    except Exception:
        return jsonify({
            "success": False,
            "error": "Impact analysis failed unexpectedly.",
        }), 500

    return jsonify({
        "success": True,
        "project_id": project_id,
        "result": result,
    }), 200
