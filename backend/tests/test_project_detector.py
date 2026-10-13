
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.project_detector import detect_project_technologies


def test_detects_flutter_project(tmp_path):
    (tmp_path / "pubspec.yaml").write_text("name: sample_flutter")
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "main.dart").write_text("void main() {}")

    result = detect_project_technologies(tmp_path)

    assert "flutter" in result["detected_technologies"]
    assert "dart" in result["detected_technologies"]
    assert result["is_supported"] is True


def test_detects_javascript_project(tmp_path):
    (tmp_path / "package.json").write_text('{"name": "sample-js"}')
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.jsx").write_text("export default function App() {}")

    result = detect_project_technologies(tmp_path)

    assert "javascript" in result["detected_technologies"]
    assert result["is_supported"] is True


def test_detects_typescript_project(tmp_path):
    (tmp_path / "package.json").write_text('{"name": "sample-ts"}')
    (tmp_path / "tsconfig.json").write_text("{}")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.tsx").write_text("export default function App() {}")

    result = detect_project_technologies(tmp_path)

    assert "typescript" in result["detected_technologies"]
    assert "javascript" in result["detected_technologies"]
    assert result["is_supported"] is True


def test_detects_python_project(tmp_path):
    (tmp_path / "requirements.txt").write_text("requests")
    (tmp_path / "app.py").write_text("print('hello')")

    result = detect_project_technologies(tmp_path)

    assert "python" in result["detected_technologies"]
    assert result["is_supported"] is True


def test_ignores_dependency_directories(tmp_path):
    (tmp_path / "app.py").write_text("print('hello')")

    node_modules = tmp_path / "node_modules"
    node_modules.mkdir()
    (node_modules / "ignored.js").write_text("console.log('ignored')")

    result = detect_project_technologies(tmp_path)

    assert result["detected_technologies"] == ["python"]
    assert result["source_file_count"] == 1
