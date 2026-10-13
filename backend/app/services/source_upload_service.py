
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath

from flask import current_app
from werkzeug.utils import secure_filename


WORKSPACE = Path(__file__).resolve().parents[2] / "data" / "source_projects"
SUPPORTED_SOURCE_EXTENSIONS = {
    ".dart",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".mts",
    ".cts",
    ".py",
}


class SourceUploadError(ValueError):
    """Raised when an uploaded source archive is invalid."""


def _safe_member_path(name):
    """Reject absolute paths and path traversal in ZIP entries."""
    if not name or "\x00" in name or "\\" in name:
        raise SourceUploadError("The ZIP contains an unsafe file path.")

    posix_path = PurePosixPath(name)
    windows_path = PureWindowsPath(name)

    if (
        posix_path.is_absolute()
        or windows_path.is_absolute()
        or windows_path.drive
        or ".." in posix_path.parts
        or ".." in windows_path.parts
    ):
        raise SourceUploadError("The ZIP contains an unsafe file path.")

    if not posix_path.parts or any(
        part in ("", ".") for part in posix_path.parts
    ):
        raise SourceUploadError("The ZIP contains an invalid file path.")

    return posix_path


def save_project_zip(project_id, uploaded_file):
    """Validate and extract a Flutter project ZIP into an isolated workspace."""
    if not uploaded_file or not uploaded_file.filename:
        raise SourceUploadError("Please select a ZIP file.")

    if secure_filename(uploaded_file.filename).lower().endswith(".zip") is False:
        raise SourceUploadError("Only .zip files are accepted.")

    max_files = current_app.config.get("MAX_SOURCE_FILES", 2000)
    max_size = current_app.config.get(
        "MAX_EXTRACTED_SIZE", 50 * 1024 * 1024
    )

    try:
        with zipfile.ZipFile(uploaded_file.stream) as archive:
            entries = archive.infolist()

            if not entries:
                raise SourceUploadError("The ZIP archive is empty.")

            if len(entries) > max_files:
                raise SourceUploadError("The ZIP contains too many entries.")

            total_size = 0
            validated_entries = []

            for entry in entries:
                member_path = _safe_member_path(entry.filename)

                # Reject symbolic links and special file types.
                unix_mode = entry.external_attr >> 16
                file_type = stat.S_IFMT(unix_mode)

                if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise SourceUploadError(
                        "The ZIP contains an unsupported file type."
                    )

                if entry.flag_bits & 0x1:
                    raise SourceUploadError(
                        "Encrypted ZIP entries are not supported."
                    )

                total_size += entry.file_size

                if total_size > max_size:
                    raise SourceUploadError(
                        "The extracted project exceeds the size limit."
                    )

                if entry.file_size > 0 and entry.compress_size == 0:
                    raise SourceUploadError(
                        "The ZIP contains an invalid compressed entry."
                    )

                validated_entries.append((entry, member_path, file_type))

            # Use only a server-generated project ID, never a client path.
            if not project_id or any(
                char not in "0123456789abcdef-" for char in project_id.lower()
            ):
                raise SourceUploadError("Invalid project ID.")

            WORKSPACE.mkdir(parents=True, exist_ok=True)
            destination = WORKSPACE / project_id
            temporary = WORKSPACE / f".{project_id}.uploading"

            if temporary.exists():
                shutil.rmtree(temporary)

            temporary.mkdir(parents=True)

            try:
                for entry, member_path, file_type in validated_entries:
                    target = temporary.joinpath(*member_path.parts)

                    # Resolve the target and confirm it remains inside staging.
                    if not target.resolve().is_relative_to(temporary.resolve()):
                        raise SourceUploadError(
                            "The ZIP contains an unsafe file path."
                        )

                    if entry.is_dir() or file_type == stat.S_IFDIR:
                        target.mkdir(parents=True, exist_ok=True)
                        continue

                    target.parent.mkdir(parents=True, exist_ok=True)

                    with archive.open(entry, "r") as source:
                        with target.open("xb") as output:
                            shutil.copyfileobj(source, output)

                # Support ZIPs with a single enclosing project folder.
                source_root = temporary
                children = list(temporary.iterdir())

                if (
                    len(children) == 1
                    and children[0].is_dir()
                    and not children[0].is_symlink()
                ):
                    source_root = children[0]

                source_files = [
                    path
                    for path in source_root.rglob("*")
                    if path.is_file()
                    and path.suffix.lower() in SUPPORTED_SOURCE_EXTENSIONS
                    and not any(
                        part in {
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
                        for part in path.relative_to(source_root).parts
                    )
                ]

                if not source_files:
                    raise SourceUploadError(
                        "No supported source files were found. "
                        "Upload a Flutter/Dart, JavaScript/TypeScript, or Python project ZIP."
                    )

                # Publish only after validation and extraction have succeeded.
                if destination.exists():
                    shutil.rmtree(destination)

                if source_root == temporary:
                    temporary.replace(destination)
                else:
                    source_root.replace(destination)
                    shutil.rmtree(temporary, ignore_errors=True)

            except Exception:
                shutil.rmtree(temporary, ignore_errors=True)
                raise

            dart_file_count = sum(
                    1 for path in source_files if path.suffix.lower() == ".dart"
            )

            return {
                "source_path": str(destination.resolve()),
                "dart_file_count": dart_file_count,
                "source_file_count": len(source_files),
            }

    except zipfile.BadZipFile as exc:
        raise SourceUploadError("The uploaded file is not a valid ZIP archive.") from exc
