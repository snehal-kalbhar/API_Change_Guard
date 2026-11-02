import sys
from pathlib import Path
import pytest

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

def test_non_object_api_changes_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="API changes must be a JSON object"):
        analyze_frontend(tmp_path, [])


def test_non_list_changes_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="'changes' must be a list"):
        analyze_frontend(tmp_path, {"changes": {}})


def test_non_object_change_entry_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="Change at index 0 must be an object"):
        analyze_frontend(tmp_path, {"changes": ["invalid"]})


def test_invalid_change_path_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="invalid path"):
        analyze_frontend(
            tmp_path,
            {"changes": [{"path": "   ", "method": "get"}]},
        )


def test_invalid_change_method_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="invalid method"):
        analyze_frontend(
            tmp_path,
            {"changes": [{"path": "/api/users", "method": 123}]},
        )

def test_multiple_dart_files_matching_same_endpoint_are_reported(tmp_path):
    """All Dart files with matching endpoint calls should be candidates."""
    file_one = tmp_path / "users_api.dart"
    file_two = tmp_path / "profile_api.dart"

    file_one.write_text(
        'client.get("/api/users");\n',
        encoding="utf-8",
    )
    file_two.write_text(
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

    reported_files = {
        item["file"] for item in result["affected_files"]
    }

    assert result["affected_files_count"] == 2
    assert reported_files == {"users_api.dart", "profile_api.dart"}


def test_missing_endpoint_path_is_ignored_without_false_match(tmp_path):
    """A change without an endpoint path should not match Dart files."""
    dart_file = tmp_path / "users_api.dart"
    dart_file.write_text(
        'client.get("/api/users");\n',
        encoding="utf-8",
    )

    result = analyze_frontend(
        tmp_path,
        {"changes": [{"type": "endpoint_removed", "method": "get"}]},
    )

    assert result["affected_files_count"] == 0
    assert result["affected_files"] == []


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
from pathlib import Path

def test_affected_file_paths_use_forward_slashes(tmp_path):
    source_dir = tmp_path / "lib" / "services"
    source_dir.mkdir(parents=True)

    source_file = source_dir / "users.js"
    source_file.write_text(
        'client.get("/api/users");\n',
        encoding="utf-8",
    )

    result = analyze_frontend(
        tmp_path,
        {"changes": [{"path": "/api/users", "method": "get"}]},
    )

    assert result["affected_files_count"] == 1
    assert result["affected_files"][0]["file"] == "lib/services/users.js"
    assert "\\" not in result["affected_files"][0]["file"]
