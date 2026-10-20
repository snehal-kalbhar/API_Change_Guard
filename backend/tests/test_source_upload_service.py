
from uuid import uuid4

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]),
)

import io
import zipfile

import pytest
from flask import Flask

from app.services import source_upload_service as upload_service


@pytest.fixture
def upload_app(tmp_path, monkeypatch):
    app = Flask(__name__)
    app.config.update(
        MAX_SOURCE_FILES=20,
        MAX_EXTRACTED_SIZE=1024 * 1024,
    )

    monkeypatch.setattr(
        upload_service,
        "WORKSPACE",
        tmp_path / "source_projects",
    )

    return app


def make_zip(files):
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)

    buffer.seek(0)
    return buffer


def test_extracts_flutter_source(upload_app):
    archive = make_zip({
        "lib/main.dart": "void main() {}",
        "lib/home.dart": "class Home {}",
    })

    project_id = str(uuid4())

    with upload_app.app_context():
        result = upload_service.save_project_zip(
            project_id,
            type("Upload", (), {
                "filename": "flutter_project.zip",
                "stream": archive,
            })(),
        )

    source = upload_service.Path(result["source_path"])

    assert result["dart_file_count"] == 2
    assert (source / "main.dart").read_text() == "void main() {}"
    assert (source / "home.dart").exists()


def test_rejects_non_zip_filename(upload_app):
    archive = make_zip({"lib/main.dart": "void main() {}"})

    project_id = str(uuid4())

    with upload_app.app_context():
        with pytest.raises(upload_service.SourceUploadError):
            upload_service.save_project_zip(
                project_id,
                type("Upload", (), {
                    "filename": "project.txt",
                    "stream": archive,
                })(),
            )


def test_rejects_path_traversal(upload_app):
    archive = make_zip({
        "../outside.dart": "unsafe",
        "lib/main.dart": "void main() {}",
    })
    project_id = str(uuid4())
    with upload_app.app_context():
        with pytest.raises(upload_service.SourceUploadError):
            upload_service.save_project_zip(
                project_id,
                type("Upload", (), {
                    "filename": "project.zip",
                    "stream": archive,
                })(),
            )


def test_rejects_zip_without_dart_files(upload_app):
    archive = make_zip({"README.md": "Not a Flutter project"})
    project_id = str(uuid4())
    with upload_app.app_context():
        with pytest.raises(upload_service.SourceUploadError):
            upload_service.save_project_zip(
                project_id,
                type("Upload", (), {
                    "filename": "project.zip",
                    "stream": archive,
                })(),
            )

def test_extracts_javascript_source(upload_app):
    archive = make_zip({
        "package.json": '{"name": "sample-js"}',
        "src/App.jsx": "export default function App() {}",
    })

    with upload_app.app_context():
        result = upload_service.save_project_zip(
            str(uuid4()),
            type("Upload", (), {
                "filename": "javascript_project.zip",
                "stream": archive,
            })(),
        )

    source = Path(result["source_path"])

    assert result["source_file_count"] == 1
    assert (source / "src" / "App.jsx").exists()


def test_extracts_typescript_source(upload_app):
    archive = make_zip({
        "package.json": '{"name": "sample-ts"}',
        "tsconfig.json": "{}",
        "src/App.tsx": "export default function App() {}",
    })

    with upload_app.app_context():
        result = upload_service.save_project_zip(
            str(uuid4()),
            type("Upload", (), {
                "filename": "typescript_project.zip",
                "stream": archive,
            })(),
        )

    source = Path(result["source_path"])

    assert result["source_file_count"] == 1
    assert (source / "src" / "App.tsx").exists()


def test_extracts_python_source(upload_app):
    archive = make_zip({
        "requirements.txt": "requests",
        "app.py": "print('hello')",
    })

    with upload_app.app_context():
        result = upload_service.save_project_zip(
            str(uuid4()),
            type("Upload", (), {
                "filename": "python_project.zip",
                "stream": archive,
            })(),
        )

    source = Path(result["source_path"])

    assert result["source_file_count"] == 1
    assert (source / "app.py").exists()


def test_rejects_windows_path_traversal(upload_app):
    archive = make_zip({
        r"..\outside.dart": "unsafe",
    })

    with upload_app.app_context():
        with pytest.raises(upload_service.SourceUploadError):
            upload_service.save_project_zip(
                str(uuid4()),
                type("Upload", (), {
                    "filename": "project.zip",
                    "stream": archive,
                })(),
            )


def test_rejects_too_many_zip_entries(upload_app):
    archive = make_zip({
        f"lib/file_{i}.dart": "class Example {}"
        for i in range(21)
    })

    with upload_app.app_context():
        with pytest.raises(upload_service.SourceUploadError):
            upload_service.save_project_zip(
                str(uuid4()),
                type("Upload", (), {
                    "filename": "project.zip",
                    "stream": archive,
                })(),
            )


def test_rejects_extracted_size_limit(upload_app):
    archive = make_zip({
        "lib/main.dart": "A" * (1024 * 1024 + 1),
    })

    with upload_app.app_context():
        with pytest.raises(upload_service.SourceUploadError):
            upload_service.save_project_zip(
                str(uuid4()),
                type("Upload", (), {
                    "filename": "project.zip",
                    "stream": archive,
                })(),
            )


def test_failed_upload_does_not_leave_staging_directory(upload_app):
    project_id = str(uuid4())
    archive = make_zip({
        "../outside.dart": "unsafe",
    })

    with upload_app.app_context():
        with pytest.raises(upload_service.SourceUploadError):
            upload_service.save_project_zip(
                project_id,
                type("Upload", (), {
                    "filename": "project.zip",
                    "stream": archive,
                })(),
            )

    workspace = upload_service.WORKSPACE
    assert not (workspace / f".{project_id}.uploading").exists()
