
import re
from pathlib import Path


SOURCE_EXTENSIONS = {
    ".dart": "dart",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".py": "python",
}

IGNORED_DIRECTORIES = {
    ".git",
    ".dart_tool",
    ".idea",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "build",
    "dist",
}


def _method_matches_line(line, method, path, language):
    """Check whether a line associates an HTTP method with an endpoint."""
    escaped_path = re.escape(path)
    escaped_method = re.escape(method)

    if language in {"dart", "javascript", "typescript"}:
        # Examples: client.get("/api/users"), axios.get("/api/users")
        patterns = [
            rf"\b{escaped_method}\s*\(\s*['\"]{escaped_path}['\"]",
        ]

        # JavaScript/TypeScript fetch() can specify the method in options.
        if language in {"javascript", "typescript"} and method.lower() == "get":
            patterns.append(
                rf"\bfetch\s*\(\s*['\"]{escaped_path}['\"]"
            )

        if language in {"javascript", "typescript"}:
            patterns.append(
                rf"\bfetch\s*\(\s*['\"]{escaped_path}['\"].*?"
                rf"\bmethod\s*:\s*['\"]{escaped_method}['\"]"
            )

    elif language == "python":
        # Examples: requests.get("/api/users"), session.post("/api/login")
        patterns = [
            rf"\b{escaped_method}\s*\(\s*['\"]{escaped_path}['\"]",
        ]

    else:
        return False

    return any(
        re.search(pattern, line, re.IGNORECASE) is not None
        for pattern in patterns
    )


def _endpoint_matches_source(source, path, method, language):
    """Check endpoint usage, optionally requiring the matching HTTP method."""
    if path not in source:
        return False

    if not method:
        return True

    return any(
        _method_matches_line(line, method, path, language)
        for line in source.splitlines()
    )


def analyze_frontend(frontend_path, api_changes):
    """
    Find source files that may be affected by API changes.

    Supports Dart, JavaScript, TypeScript, and Python.
    Detection is text-based; matches are candidates, not guaranteed impacts.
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

    source_files = []

    for source_file in root.rglob("*"):
        if not source_file.is_file():
            continue

        if source_file.suffix.lower() not in SOURCE_EXTENSIONS:
            continue

        relative_path = source_file.relative_to(root)

        if any(
            part in IGNORED_DIRECTORIES
            for part in relative_path.parts[:-1]
        ):
            continue

        source_files.append(source_file)

    results = []

    for source_file in source_files:
        language = SOURCE_EXTENSIONS[source_file.suffix.lower()]

        try:
            source = source_file.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        matched_changes = []

        for change in changes:
            path = change.get("path")
            method = change.get("method")
            message = change.get("message", "")

            if not path:
                continue

            if _endpoint_matches_source(
                source, path, method, language
            ):
                matched_changes.append({
                    "type": change.get("type"),
                    "severity": change.get("severity"),
                    "path": path,
                    "method": method,
                    "message": message,
                })

        if not matched_changes:
            continue

        evidence = []

        for line_number, line in enumerate(source.splitlines(), start=1):
            for change in matched_changes:
                path = change.get("path")
                method = change.get("method")

                if not path or path not in line:
                    continue

                if method and not _method_matches_line(
                    line, method, path, language
                ):
                    continue

                evidence.append({
                    "line": line_number,
                    "text": line.strip(),
                })

        results.append({
            "file": str(source_file.relative_to(root)),
            "absolute_path": str(source_file),
            "matched_changes": matched_changes,
            "evidence": evidence,
        })

    return {
        "frontend_root": str(root),
        "files_scanned": len(source_files),
        "affected_files_count": len(results),
        "affected_files": results,
        "analysis_note": (
            "Text-based candidate detection only. "
            "A file not listed is not guaranteed to be unaffected."
        ),
    }

def test_javascript_api_endpoint_is_detected(tmp_path):
    source_file = tmp_path / "users.js"
    source_file.write_text(
        'client.get("/api/users");\n',
        encoding="utf-8",
    )

    result = analyze_frontend(
        tmp_path,
        {"changes": [{"path": "/api/users", "method": "get"}]},
    )

    assert result["affected_files_count"] == 1
    assert result["affected_files"][0]["file"] == "users.js"
    assert result["affected_files"][0]["evidence"][0]["line"] == 1


def test_typescript_api_endpoint_is_detected(tmp_path):
    source_file = tmp_path / "users.ts"
    source_file.write_text(
        'axios.get("/api/users");\n',
        encoding="utf-8",
    )

    result = analyze_frontend(
        tmp_path,
        {"changes": [{"path": "/api/users", "method": "get"}]},
    )

    assert result["affected_files_count"] == 1
    assert result["affected_files"][0]["file"] == "users.ts"


def test_python_api_endpoint_is_detected(tmp_path):
    source_file = tmp_path / "users.py"
    source_file.write_text(
        'requests.get("/api/users")\n',
        encoding="utf-8",
    )

    result = analyze_frontend(
        tmp_path,
        {"changes": [{"path": "/api/users", "method": "get"}]},
    )

    assert result["affected_files_count"] == 1
    assert result["affected_files"][0]["file"] == "users.py"
