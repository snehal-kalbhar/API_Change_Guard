

import re
from pathlib import Path


HTTP_METHODS = {
    "get", "post", "put", "patch", "delete",
    "head", "options"
}


def analyze_frontend(frontend_path, api_changes):
    """
    Identify Dart files that are candidates for API impact.
    This is text-based detection, not a full Dart parser.
    """
    root = Path(frontend_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError(f"Frontend directory does not exist: {root}")

    if not isinstance(api_changes, dict):
        raise ValueError("API changes must be a JSON object.")

    changes = api_changes.get("changes", [])
    if not isinstance(changes, list):
        raise ValueError("'changes' must be a list.")

    for index, change in enumerate(changes):
        if not isinstance(change, dict):
            raise ValueError(
                f"Change at index {index} must be an object."
            )

        path = change.get("path")
        if path is not None and (
            not isinstance(path, str) or not path.strip()
        ):
            raise ValueError(
                f"Change at index {index} has an invalid path."
            )

        method = change.get("method")
        if method is not None and (
            not isinstance(method, str) or not method.strip()
        ):
            raise ValueError(
                f"Change at index {index} has an invalid method."
            )

    results = []
    excluded_directories = {".dart_tool", "build", ".git", ".idea"}
    dart_files = []

    for dart_file in root.rglob("*.dart"):
        relative_path = dart_file.relative_to(root)

        if any(
            part in excluded_directories
            for part in relative_path.parts[:-1]
        ):
            continue

        dart_files.append(dart_file)

    for dart_file in dart_files:
        try:
            source = dart_file.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        matched_changes = []

        for change in changes:
            path = change.get("path")
            method = change.get("method")
            message = change.get("message", "")

            if not path:
                continue

            endpoint_found = re.search(re.escape(path), source) is not None
            method_found = False

            if method:
                endpoint_call_pattern = (
                    rf"\b{re.escape(method)}\s*"
                    rf"\(\s*['\"]{re.escape(path)}['\"]"
                )
                method_found = re.search(
                    endpoint_call_pattern, source, re.IGNORECASE
                ) is not None

            if endpoint_found and (method_found or not method):
                matched_changes.append({
                    "type": change.get("type"),
                    "severity": change.get("severity"),
                    "path": path,
                    "method": method,
                    "message": message,
                })

        if matched_changes:
            evidence = []

            for line_number, line in enumerate(source.splitlines(), start=1):
                for change in matched_changes:
                    path = change.get("path")
                    method = change.get("method")

                    if not path or path not in line:
                        continue

                    if method:
                        pattern = (
                            rf"\b{re.escape(method)}\s*"
                            rf"\(\s*['\"]{re.escape(path)}['\"]"
                        )
                        if not re.search(pattern, line, re.IGNORECASE):
                            continue

                    evidence.append({
                        "line": line_number,
                        "text": line.strip(),
                    })

            results.append({
                "file": str(dart_file.relative_to(root)),
                "absolute_path": str(dart_file),
                "matched_changes": matched_changes,
                "evidence": evidence,
            })

    return {
        "frontend_root": str(root),
        "files_scanned": len(dart_files),
        "affected_files_count": len(results),
        "affected_files": results,
        "analysis_note": (
            "Text-based candidate detection only. "
            "A file not listed is not guaranteed to be unaffected."
        ),
    }
