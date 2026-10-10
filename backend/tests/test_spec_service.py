
import sys
from pathlib import Path

# Allow Python to locate the backend application.
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import pytest

from app.services.spec_service import parse_openapi_file


def test_valid_openapi_yaml_is_accepted():
    """A valid OpenAPI YAML specification should be accepted."""

    spec_text = b"""
openapi: 3.0.3
info:
  title: Demo API
  version: 1.0.0
paths:
  /users:
    get:
      responses:
        "200":
          description: Success
"""

    spec = parse_openapi_file(spec_text)

    assert spec["openapi"] == "3.0.3"
    assert "/users" in spec["paths"]


def test_invalid_yaml_is_rejected():
    """Malformed YAML should raise a validation error."""

    invalid_text = b"openapi: [this is not valid"

    with pytest.raises(ValueError):
        parse_openapi_file(invalid_text)


def test_missing_openapi_version_is_rejected():
    """A specification without an OpenAPI or Swagger version is rejected."""

    invalid_spec = b"""
info:
  title: Demo API
  version: 1.0.0
paths: {}
"""

    with pytest.raises(ValueError):
        parse_openapi_file(invalid_spec)


def test_non_object_specification_is_rejected():
    """A YAML list instead of a specification object is rejected."""

    invalid_spec = b"- item1\n- item2\n"

    with pytest.raises(ValueError):
        parse_openapi_file(invalid_spec)
