
from pathlib import Path


SOURCE_EXTENSIONS = {
    "dart": {".dart"},
    "javascript": {".js", ".jsx", ".mjs", ".cjs"},
    "typescript": {".ts", ".tsx", ".mts", ".cts"},
    "python": {".py"},
}

PROJECT_MARKERS = {
    "flutter": {"pubspec.yaml"},
    "javascript": {"package.json"},
    "typescript": {"tsconfig.json"},
    "python": {
        "requirements.txt",
        "pyproject.toml",
        "Pipfile",
        "setup.py",
    },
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


def detect_project_technologies(source_path):
    """Detect supported technologies from source files and project markers."""
    root = Path(source_path).resolve()

    if not root.is_dir():
        raise ValueError("The project source directory does not exist.")

    technologies = set()
    source_file_count = 0

    for current_dir, directories, filenames in __import__("os").walk(root):
        directories[:] = [
            name for name in directories
            if name not in IGNORED_DIRECTORIES
        ]

        current_path = Path(current_dir)

        for filename in filenames:
            file_path = current_path / filename

            for technology, markers in PROJECT_MARKERS.items():
                if filename in markers:
                    technologies.add(technology)

            suffix = file_path.suffix.lower()

            for technology, extensions in SOURCE_EXTENSIONS.items():
                if suffix in extensions:
                    technologies.add(technology)
                    source_file_count += 1

    if "typescript" in technologies:
        technologies.add("javascript")

    return {
        "detected_technologies": sorted(technologies),
        "source_file_count": source_file_count,
        "is_supported": bool(technologies),
    }
