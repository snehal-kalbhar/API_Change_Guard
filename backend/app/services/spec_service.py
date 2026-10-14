
import json
from datetime import datetime, timezone

import yaml
from openapi_spec_validator import validate


def parse_openapi_file(file_bytes):
    """Parse and validate an OpenAPI JSON or YAML file."""
    try:
        text = file_bytes.decode("utf-8-sig")
        spec = yaml.safe_load(text)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ValueError("File is not valid UTF-8 JSON/YAML.") from exc

    if not isinstance(spec, dict):
        raise ValueError("OpenAPI specification must be a JSON/YAML object.")

    if not ("openapi" in spec or "swagger" in spec):
        raise ValueError(
            "Missing 'openapi' or 'swagger' version field."
        )

    try:
        validate(spec)
    except Exception as exc:
        raise ValueError(
            f"OpenAPI validation failed: {exc}"
        ) from exc

    return spec


def create_baseline(project, spec, filename):
    """Build the initial baseline record for a project."""
    if project.get("baseline") is not None:
        raise FileExistsError(
            "This project already has a baseline. Replacing it is not allowed."
        )

    version = (
        spec.get("info", {}).get("version")
        or spec.get("openapi")
        or spec.get("swagger")
    )

    return {
        "filename": filename,
        "version": version,
        "spec": spec,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }