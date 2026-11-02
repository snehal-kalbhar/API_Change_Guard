
import json
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone




# backend/data/projects.json
DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "projects.json"


def _read_projects():
    """Read all registered projects from local JSON storage."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    if not DATA_FILE.exists():
        return []

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            projects = json.load(file)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Project storage contains invalid JSON.") from exc

    if not isinstance(projects, list):
        raise RuntimeError("Project storage must contain a JSON list.")

    return projects


def _write_projects(projects):
    """Save project records to local JSON storage."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = DATA_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(projects, file, indent=2, ensure_ascii=False)

    temporary_file.replace(DATA_FILE)


def get_all_projects():
    """Return all registered projects."""
    return _read_projects()


def get_project_by_id(project_id):
    """Find a project by its unique ID."""
    return next(
        (project for project in _read_projects()
         if project["id"] == project_id),
        None,
    )


def create_project(name, description="", repository_url=""):
    """Create and persist a new project."""
    clean_name = name.strip()

    project = {
        "id": str(uuid4()),
        "name": clean_name,
        "description": description.strip(),
        "repository_url": repository_url.strip(),
        "baseline": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    projects = _read_projects()
    projects.append(project)
    _write_projects(projects)

    return project


def save_project_baseline(project_id, baseline):
    """Save the initial API baseline for a project."""
    projects = _read_projects()

    for project in projects:
        if project["id"] == project_id:
            if project.get("baseline") is not None:
                raise FileExistsError(
                    "This project already has an API baseline."
                )

            project["baseline"] = baseline
            _write_projects(projects)
            return project

    return None

def save_project_source(project_id, source_metadata):
    """Save uploaded source metadata for an existing project."""
    projects = _read_projects()

    for project in projects:
        if project["id"] == project_id:
            project["source"] = source_metadata
            _write_projects(projects)
            return project

    return None


def save_project_comparison(project_id, comparison):
    """Save a comparison report and impact analysis for a project."""
    projects = _read_projects()

    for project in projects:
        if project["id"] == project_id:
            comparisons = project.setdefault("comparisons", [])
            comparisons.append(comparison)
            _write_projects(projects)
            return comparison

    return None


def get_project_comparisons(project_id):
    """Return all saved comparisons for one project."""
    project = get_project_by_id(project_id)

    if project is None:
        return None

    return project.get("comparisons", [])


def get_project_comparison(project_id, comparison_id):
    """Return one saved comparison belonging to a project."""
    comparisons = get_project_comparisons(project_id)

    if comparisons is None:
        return None

    return next(
        (
            comparison
            for comparison in comparisons
            if comparison.get("comparison_id") == comparison_id
        ),
        None,
    )


def get_all_comparisons():
    """Return all saved comparisons across all projects."""
    comparisons = []

    for project in _read_projects():
        for comparison in project.get("comparisons", []):
            comparisons.append(comparison)

    return comparisons
