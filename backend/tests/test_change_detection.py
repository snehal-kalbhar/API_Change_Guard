import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.project_detector import detect_project_technologies

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# Allow Python to locate the backend application.
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.change_detection_service import detect_api_changes


def test_removed_endpoint_is_breaking():
    """Removing an existing endpoint should be a breaking change."""

    old_spec = {
        "paths": {
            "/users": {
                "get": {
                    "responses": {
                        "200": {"description": "Success"}
                    }
                }
            }
        }
    }

    new_spec = {"paths": {}}

    report = detect_api_changes(old_spec, new_spec)

    assert report["total_changes"] == 1
    assert report["breaking_changes"] == 1
    assert report["changes"][0]["type"] == "endpoint_removed"


def test_added_endpoint_is_non_breaking():
    """Adding an endpoint should be classified as non-breaking."""

    old_spec = {"paths": {}}

    new_spec = {
        "paths": {
            "/products": {
                "get": {
                    "responses": {
                        "200": {"description": "Success"}
                    }
                }
            }
        }
    }

    report = detect_api_changes(old_spec, new_spec)

    assert report["total_changes"] == 1
    assert report["non_breaking_changes"] == 1
    assert report["changes"][0]["type"] == "endpoint_added"


def test_unchanged_spec_has_no_changes():
    """Identical specifications should produce an empty change report."""

    spec = {
        "paths": {
            "/users": {
                "get": {
                    "responses": {
                        "200": {"description": "Success"}
                    }
                }
            }
        }
    }

    report = detect_api_changes(spec, spec)

    assert report["total_changes"] == 0
    assert report["breaking_changes"] == 0
    assert report["potentially_breaking_changes"] == 0
    assert report["non_breaking_changes"] == 0
    assert report["changes"] == []



def test_newly_required_request_field_is_breaking():
    """A newly required request field should be breaking."""

    old_spec = {
        "paths": {
            "/users": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "email": {"type": "string"}
                                    },
                                    "required": ["name"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Success"}
                    }
                }
            }
        }
    }

    new_spec = {
        "paths": {
            "/users": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "email": {"type": "string"}
                                    },
                                    "required": ["name", "email"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Success"}
                    }
                }
            }
        }
    }

    report = detect_api_changes(old_spec, new_spec)

    assert report["total_changes"] == 1
    assert report["breaking_changes"] == 1
    assert report["changes"][0]["type"] == "request_field_became_required"


def test_removed_response_field_is_breaking():
    """Removing a response field should be a breaking change."""

    old_spec = {
        "paths": {
            "/users": {
                "get": {
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer"},
                                            "name": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    new_spec = {
        "paths": {
            "/users": {
                "get": {
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    report = detect_api_changes(old_spec, new_spec)

    assert report["total_changes"] == 1
    assert report["breaking_changes"] == 1
    assert report["changes"][0]["type"] == "response_field_removed"


def test_removed_response_field_inside_array_is_breaking():
    """Removing a field from array items should be a breaking change."""

    old_spec = {
        "paths": {
            "/users": {
                "get": {
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer"},
                                                "email": {"type": "string"},
                                            },
                                        },
                                    }
                                }
                            },
                        }
                    }
                }
            }
        }
    }

    new_spec = {
        "paths": {
            "/users": {
                "get": {
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer"},
                                            },
                                        },
                                    }
                                }
                            },
                        }
                    }
                }
            }
        }
    }

    report = detect_api_changes(old_spec, new_spec)

    assert report["total_changes"] == 1
    assert report["breaking_changes"] == 1
    assert report["changes"][0]["type"] == "response_field_removed"
    assert "email" in report["changes"][0]["message"]
