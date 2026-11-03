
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
        raise RuntimeError(
            "Project storage contains invalid JSON."
        ) from exc

    if not isinstance(projects, list):
        raise RuntimeError(
            "Project storage must contain a JSON list."
        )

    return projects


def _write_projects(projects):
    """Save project records to local JSON storage."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = DATA_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(
            projects,
            file,
            indent=2,
            ensure_ascii=False,
        )

    temporary_file.replace(DATA_FILE)


def get_all_projects():
    """Return all registered projects."""
    return _read_projects()


def get_all_comparisons():
    """Return all saved API comparisons across projects."""
    comparisons = []

    for project in _read_projects():
        project_comparisons = project.get("comparisons", [])

        if not isinstance(project_comparisons, list):
            continue

        for comparison in project_comparisons:
            if isinstance(comparison, dict):
                item = dict(comparison)
                item.setdefault(
                    "project_name",
                    project.get("name", "")
                )
                comparisons.append(item)

    return comparisons


def get_project_by_id(project_id):
    """Find a project by its unique ID."""
    return next(
        (
            project
            for project in _read_projects()
            if project.get("id") == project_id
        ),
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
        "comparisons": [],
    }

    projects = _read_projects()
    projects.append(project)
    _write_projects(projects)

    return project


def save_project_baseline(project_id, baseline):
    """Save the initial API baseline for a project."""
    projects = _read_projects()

    for project in projects:
        if project.get("id") == project_id:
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
        if project.get("id") == project_id:
            project["source"] = source_metadata
            _write_projects(projects)

            return project

    return None


def save_project_comparison(project_id, change_report):
    """Save an API comparison result for an existing project."""
    projects = _read_projects()

    for project in projects:
        if project.get("id") == project_id:
            comparisons = project.setdefault("comparisons", [])

            # Recover safely if older project data has an invalid value.
            if not isinstance(comparisons, list):
                comparisons = []
                project["comparisons"] = comparisons

            comparison = {
                "comparison_id": str(uuid4()),
                "project_id": project_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "change_report": change_report,
            }

            comparisons.append(comparison)
            _write_projects(projects)

            return comparison

    return None


def get_project_comparisons(project_id):
    """Return all saved API comparisons for a project."""
    project = get_project_by_id(project_id)

    if project is None:
        return []

    comparisons = project.get("comparisons", [])

    if not isinstance(comparisons, list):
        return []

    return comparisons
