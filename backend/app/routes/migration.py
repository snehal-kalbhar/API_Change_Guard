
from pathlib import Path, PurePosixPath, PureWindowsPath

from flask import Blueprint, jsonify, request

from app.services.project_service import get_project_by_id
from app.services.source_upload_service import SUPPORTED_SOURCE_EXTENSIONS
from app.analyzers.frontend_analyzer import analyze_frontend
from app.ai.migration_agent import MigrationAgent
from app.ai.verification_agent import VerificationAgent


migration_bp = Blueprint("migration", __name__)

MAX_SOURCE_CODE_SIZE = 1 * 1024 * 1024  # 1 MB


def _load_project_source(project, file_path, api_change):
    """Safely load a candidate source file from an uploaded project."""

    source_metadata = project.get("source")

    if not isinstance(source_metadata, dict):
        raise ValueError("No source project has been uploaded.")

    source_path = source_metadata.get("source_path")

    if not isinstance(source_path, str) or not source_path.strip():
        raise ValueError("Uploaded source project path is unavailable.")

    try:
        root = Path(source_path).resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError(
            "Uploaded source project directory is unavailable."
        ) from exc

    if not root.is_dir():
        raise ValueError("Uploaded source project directory is unavailable.")

    if (
        not isinstance(file_path, str)
        or not file_path.strip()
        or "\\" in file_path
        or "\x00" in file_path
    ):
        raise ValueError("Provide a valid relative source file path.")

    posix_path = PurePosixPath(file_path)
    windows_path = PureWindowsPath(file_path)

    if (
        posix_path.is_absolute()
        or windows_path.is_absolute()
        or windows_path.drive
        or ".." in posix_path.parts
        or not posix_path.parts
    ):
        raise ValueError("Absolute paths and path traversal are not allowed.")

    candidate = root.joinpath(*posix_path.parts)

    try:
        resolved_file = candidate.resolve(strict=True)
        resolved_file.relative_to(root)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError(
            "The requested file does not exist inside the uploaded project."
        ) from exc

    if candidate.is_symlink() or not resolved_file.is_file():
        raise ValueError("The requested path is not a supported regular file.")

    if resolved_file.suffix.lower() not in SUPPORTED_SOURCE_EXTENSIONS:
        raise ValueError("The requested file type is not supported.")

    # Confirm that the file is one of the analyzer's candidate files.
    analysis = analyze_frontend(root, api_change)

    candidate_paths = {
        PurePosixPath(
            str(item["file"]).replace("\\", "/")
        ).as_posix()
        for item in analysis["affected_files"]
    }

    normalized_file_path = PurePosixPath(file_path).as_posix()

    if normalized_file_path not in candidate_paths:
        raise ValueError(
            "The selected file was not identified as an affected "
            "candidate for the supplied API changes. Run impact "
            "analysis again."
        )

    try:
        source_code = resolved_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError("The selected source file could not be read as UTF-8.") from exc

    if not source_code.strip():
        raise ValueError("The selected source file is empty.")

    if len(source_code.encode("utf-8")) > MAX_SOURCE_CODE_SIZE:
        raise ValueError("The selected source file exceeds the 1 MB limit.")

    return source_code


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
    file_path = data.get("file_path")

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

    # Automatic source-loading mode.
    if file_path is not None:
        try:
            source_code = _load_project_source(
                project=project,
                file_path=file_path,
                api_change=api_change,
            )
        except ValueError as exc:
            return jsonify({
                "success": False,
                "error": str(exc),
            }), 400

    # Backward-compatible manual source mode.
    elif not isinstance(source_code, str) or not source_code.strip():
        return jsonify({
            "success": False,
            "error": (
                "Provide either a valid 'file_path' from an uploaded "
                "project or a non-empty 'source_code'."
            ),
        }), 400

    if len(source_code.encode("utf-8")) > MAX_SOURCE_CODE_SIZE:
        return jsonify({
            "success": False,
            "error": "Source code exceeds the 1 MB limit.",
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

    response_data = {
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
    }

    if file_path is not None:
        response_data["file_path"] = file_path
        response_data["original_code"] = source_code

    return jsonify(response_data), 200
