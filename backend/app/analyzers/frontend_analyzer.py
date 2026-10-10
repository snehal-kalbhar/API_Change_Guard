
import re
from pathlib import Path


HTTP_METHODS = {
    "get", "post", "put", "patch", "delete",
    "head", "options"
}


def analyze_frontend(frontend_path, api_changes):
    """
    Scan Dart files and identify candidates potentially affected
    by API contract changes.

    This is a lightweight text-based analyzer, not a full Dart parser.
    """

    root = Path(frontend_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError(f"Frontend directory does not exist: {root}")

    changes = api_changes.get("changes", [])
    results = []

    dart_files = list(root.rglob("*.dart"))

    for dart_file in dart_files:
        # Skip generated/build-related directories.
        if any(
            part in {
                ".dart_tool", "build", ".git", ".idea"
            }
            for part in dart_file.parts
        ):
            continue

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

            # Find the endpoint string in Dart source.
            endpoint_pattern = re.escape(path)
            endpoint_found = re.search(
                endpoint_pattern, source
            ) is not None

            # Look for an HTTP method near the endpoint reference.
            method_found = False

            if method:
                method_pattern = re.escape(method.lower())
                method_found = re.search(
                    rf"\b{method_pattern}\b",
                    source,
                    re.IGNORECASE
                ) is not None

            # Endpoint additions/removals can matter even when
            # the HTTP method is not present in the source.
            if endpoint_found and (
                method_found or not method
            ):
                matched_changes.append({
                    "type": change.get("type"),
                    "severity": change.get("severity"),
                    "path": path,
                    "method": method,
                    "message": message,
                })

        if matched_changes:
            results.append({
                "file": str(dart_file.relative_to(root)),
                "absolute_path": str(dart_file),
                "matched_changes": matched_changes,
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
