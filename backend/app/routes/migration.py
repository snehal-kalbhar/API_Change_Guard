
from pathlib import Path

from flask import Blueprint, jsonify, request

from app.services.project_service import (
    get_project_by_id,
    get_project_comparisons,
)
from app.analyzers.frontend_analyzer import analyze_frontend
from app.ai.migration_agent import MigrationAgent
from app.ai.verification_agent import VerificationAgent


migration_bp = Blueprint("migration", __name__)


@migration_bp.get("/projects/<project_id>/fix-preview-data")
def get_fix_preview_data(project_id):
    """Return latest API changes and an affected source file for Fix Preview."""

    project = get_project_by_id(project_id)

    if project is None:
        return jsonify({
            "success": False,
            "error": "Project not found.",
        }), 404

    source = project.get("source")

    if not isinstance(source, dict) or not source.get("source_path"):
        return jsonify({
            "success": False,
            "error": "Upload a source project ZIP first.",
        }), 409

    source_root = Path(source["source_path"]).resolve()

    if not source_root.is_dir():
        return jsonify({
            "success": False,
            "error": "Uploaded source directory is missing. Re-upload the source ZIP.",
        }), 404

    comparisons = get_project_comparisons(project_id)

    if not comparisons:
        return jsonify({
            "success": False,
            "error": "No API comparison found. Run Compare API first.",
        }), 409

    latest_comparison = max(
        comparisons,
        key=lambda item: item.get("created_at", ""),
    )

    api_change = latest_comparison.get("change_report")

    if not isinstance(api_change, dict) or not isinstance(
        api_change.get("changes"), list
    ):
        return jsonify({
            "success": False,
            "error": "Latest comparison does not contain valid API changes.",
        }), 422

    try:
        analysis = analyze_frontend(
            frontend_path=str(source_root),
            api_changes=api_change,
        )
    except (ValueError, OSError) as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 422

    affected_files = analysis.get("affected_files", [])

    if not affected_files:
        return jsonify({
            "success": False,
            "error": (
                "No source file matched the changed API endpoints. "
                "Check the API paths and uploaded source code."
            ),
            "analysis": analysis,
        }), 404

    selected_file = affected_files[0]
    relative_path = selected_file.get("file")
    file_path = (source_root / relative_path).resolve()

    if not file_path.is_relative_to(source_root) or not file_path.is_file():
        return jsonify({
            "success": False,
            "error": "Selected source file is invalid.",
        }), 422

    try:
        original_code = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return jsonify({
            "success": False,
            "error": "Could not read the selected source file.",
        }), 422

    return jsonify({
        "success": True,
        "project_id": project_id,
        "project_name": project.get("name", ""),
        "file_path": relative_path,
        "original_code": original_code,
        "api_change": api_change,
        "comparison_id": latest_comparison.get("comparison_id"),
        "affected_files_count": len(affected_files),
        "message": "Fix Preview data loaded successfully.",
    }), 200


@migration_bp.post("/projects/<project_id>/generate-fix")
def generate_fix(project_id):
    """Generate and verify a proposed frontend code fix."""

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

    api_change = data.get("api_change")
    source_code = data.get("source_code")

    if not isinstance(api_change, dict):
        return jsonify({
            "success": False,
            "error": "'api_change' must be a JSON object.",
        }), 400

    if not isinstance(api_change.get("changes"), list):
        return jsonify({
            "success": False,
            "error": "'api_change' must contain a 'changes' list.",
        }), 400

    if not isinstance(source_code, str) or not source_code.strip():
        return jsonify({
            "success": False,
            "error": "'source_code' must be a non-empty string.",
        }), 400

    try:
        proposed_code = MigrationAgent().generate_fix(
            api_change=api_change,
            source_code=source_code,
        )

        if not isinstance(proposed_code, str) or not proposed_code.strip():
            return jsonify({
                "success": False,
                "error": "The AI did not generate a usable code proposal.",
            }), 502

        verification = VerificationAgent().verify(
            api_change=api_change,
            original_code=source_code,
            fixed_code=proposed_code,
        )

    except Exception as exc:
        print("Generate-fix error:", repr(exc), flush=True)
        return jsonify({
            "success": False,
            "error": (
                "Code generation or verification failed. "
                "Check AI service availability."
            ),
        }), 502

    if not isinstance(verification, str):
        verification = "REJECTED\nInvalid verification response."

    lines = verification.splitlines()
    verdict = lines[0].strip().upper() if lines else "REJECTED"

    if verdict not in {"VERIFIED", "REJECTED"}:
        verdict = "REJECTED"
        explanation = "The verification response was invalid."
    else:
        explanation = "\n".join(lines[1:]).strip()

        if not explanation:
            verdict = "REJECTED"
            explanation = "The verification response has no explanation."

    return jsonify({
        "success": True,
        "project_id": project_id,
        "proposed_code": proposed_code,
        "verification": {
            "verdict": verdict,
            "explanation": explanation,
            "method": "ai_review",
        },
        "technical_validation": {
            "status": "not_run",
            "message": (
                "No compiler, analyzer, formatter, or test suite "
                "was run on the proposed code."
            ),
        },
        "validation": {
            "status": "not_run",
            "message": (
                "Automated syntax, compilation, and functional tests "
                "have not been run on this proposal."
            ),
        },
        "original_code_modified": False,
        "message": (
            "Proposed fix generated and reviewed by AI. "
            "Technical validation has not been performed. "
            "Review and test the code before using it."
        ),
    }), 200
