from flask import Blueprint, jsonify, request

from app.services.project_service import get_project_by_id
from app.ai.migration_agent import MigrationAgent
from app.ai.verification_agent import VerificationAgent


migration_bp = Blueprint("migration", __name__)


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