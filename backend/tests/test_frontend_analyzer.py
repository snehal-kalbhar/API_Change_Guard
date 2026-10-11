import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.analyzers.frontend_analyzer import analyze_frontend


def test_endpoint_match_includes_source_line(tmp_path):
    """A matched Dart file should provide line-level evidence."""
    dart_file = tmp_path / "users_api.dart"
    dart_file.write_text(
    'client.get("/api/users");\n',
    encoding="utf-8",
)

    api_changes = {
        "changes": [
            {
                "type": "endpoint_removed",
                "severity": "breaking",
                "path": "/api/users",
                "method": "get",
                "message": "GET /api/users was removed",
            }
        ]
    }

    result = analyze_frontend(tmp_path, api_changes)

    assert result["affected_files"][0]["evidence"][0]["line"] == 1
    assert 'client.get("/api/users");' in result["affected_files"][0]["evidence"][0]["text"]


def test_unrelated_http_method_does_not_prove_endpoint_usage(tmp_path):
    """An unrelated GET elsewhere in a file is insufficient evidence."""
    dart_file = tmp_path / "users_api.dart"
    dart_file.write_text(
        'final endpoint = "/api/users";\n'
        'client.post("/api/login");\n',
        encoding="utf-8",
    )

    api_changes = {
        "changes": [
            {
                "type": "endpoint_removed",
                "severity": "breaking",
                "path": "/api/users",
                "method": "get",
                "message": "GET /api/users was removed",
            }
        ]
    }

    result = analyze_frontend(tmp_path, api_changes)

    assert result["affected_files_count"] == 0


def test_dart_files_in_excluded_directories_are_ignored(tmp_path):
    """Dart files in generated/build directories must not be analyzed."""
    build_dir = tmp_path / "build"
    build_dir.mkdir()

    dart_file = build_dir / "generated_api.dart"
    dart_file.write_text(
        'client.get("/api/users");\n',
        encoding="utf-8",
    )

    api_changes = {
        "changes": [
            {
                "type": "endpoint_removed",
                "severity": "breaking",
                "path": "/api/users",
                "method": "get",
                "message": "GET /api/users was removed",
            }
        ]
    }

    result = analyze_frontend(tmp_path, api_changes)

    assert result["affected_files_count"] == 0
    assert result["files_scanned"] == 0
