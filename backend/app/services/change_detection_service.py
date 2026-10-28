
HTTP_METHODS = {
    "get", "post", "put", "patch", "delete",
    "options", "head", "trace"
}


def _resolve_schema(schema, spec=None, seen=None):
    """Resolve local OpenAPI references without changing schema structure."""
    if not isinstance(schema, dict):
        return {}

    if seen is None:
        seen = set()

    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/") and spec is not None:
        if ref in seen:
            return {
                key: value
                for key, value in schema.items()
                if key != "$ref"
            }

        target = spec
        try:
            for part in ref[2:].split("/"):
                part = part.replace("~1", "/").replace("~0", "~")
                target = target[part]

            if isinstance(target, dict):
                resolved = _resolve_schema(target, spec, seen | {ref})
                return {
                    **resolved,
                    **{
                        key: value
                        for key, value in schema.items()
                        if key != "$ref"
                    },
                }
        except (KeyError, TypeError):
            pass

    return schema

def _compare_schema_fields(
    old_schema,
    new_schema,
    path,
    method,
    add_change,
    location="response",
    prefix="",
    old_spec=None,
    new_spec=None
):
    """Recursively compare object fields and detect incompatible type changes."""
    old_original_type = old_schema.get("type") if isinstance(old_schema, dict) else None
    new_original_type = new_schema.get("type") if isinstance(new_schema, dict) else None

    old_schema = _resolve_schema(old_schema, old_spec)
    new_schema = _resolve_schema(new_schema, new_spec)

    old_type = old_original_type or old_schema.get("type")
    new_type = new_original_type or new_schema.get("type")

    if old_type and new_type and old_type != new_type:
        add_change(
            f"{location}_schema_type_changed",
            "breaking",
            path,
            method,
            f"{location.capitalize()} schema type changed "
            f"from '{old_type}' to '{new_type}'."
        )
        return
        # Compare array item schemas without unwrapping nested arrays.
    old_items = old_schema.get("items")
    new_items = new_schema.get("items")

    if isinstance(old_items, dict) and isinstance(new_items, dict):
        _compare_schema_fields(
            old_items,
            new_items,
            path,
            method,
            add_change,
            location=location,
            prefix=prefix,
            old_spec=old_spec,
            new_spec=new_spec,
        )
    elif isinstance(old_items, dict) != isinstance(new_items, dict):
        add_change(
            f"{location}_array_items_structure_changed",
            "breaking",
            path,
            method,
            f"{location.capitalize()} array item structure changed "
            f"for {method.upper()} {path}.",
        )
    old_properties = old_schema.get("properties", {})
    new_properties = new_schema.get("properties", {})

    if not isinstance(old_properties, dict):
        old_properties = {}
    if not isinstance(new_properties, dict):
        new_properties = {}

    for field in sorted(old_properties.keys() - new_properties.keys()):
        field_path = f"{prefix}.{field}" if prefix else field

        add_change(
            f"{location}_field_removed",
            "breaking",
            path,
            method,
            f"{location.capitalize()} field '{field_path}' was removed "
            f"from {method.upper()} {path}."
        )

    for field in sorted(old_properties.keys() & new_properties.keys()):
        old_field_schema = old_properties[field]
        new_field_schema = new_properties[field]
        field_path = f"{prefix}.{field}" if prefix else field

        if not isinstance(old_field_schema, dict):
            old_field_schema = {}
        if not isinstance(new_field_schema, dict):
            new_field_schema = {}

        old_type = old_field_schema.get("type")
        new_type = new_field_schema.get("type")

        if old_type and new_type and old_type != new_type:
            add_change(
                f"{location}_field_type_changed",
                "breaking",
                path,
                method,
                f"{location.capitalize()} field '{field_path}' changed "
                f"type from '{old_type}' to '{new_type}'."
            )

        _compare_schema_fields(
            old_field_schema,
            new_field_schema,
            path,
            method,
            add_change,
            location=location,
            prefix=field_path,
            old_spec=old_spec,
            new_spec=new_spec
        )
    old_required = set(old_schema.get("required", []))
    new_required = set(new_schema.get("required", []))

    for field in sorted(new_required - old_required):
        if field in old_properties:
            severity = (
                "potentially_breaking"
                if location == "response"
                else "breaking"
            )
            field_path = f"{prefix}.{field}" if prefix else field
            add_change(
                f"{location}_field_became_required",
                severity,
                path,
                method,
                f"{location.capitalize()} field '{field_path}' is now required."
            )

def detect_api_changes(old_spec, new_spec):
    """
    Compare an existing OpenAPI baseline with a new specification.

    This is a first-pass structural comparison, not a complete
    OpenAPI compatibility checker.
    """
    changes = []

    old_paths = old_spec.get("paths", {})
    new_paths = new_spec.get("paths", {})

    def add_change(change_type, severity, path, method, message):
        changes.append({
            "type": change_type,
            "severity": severity,
            "path": path,
            "method": method.upper() if method else None,
            "message": message
        })

    def normalize_operations(operations):
        """Normalize HTTP method names but retain path-level parameters."""
        return {
            key.lower() if key.lower() in HTTP_METHODS else key: value
            for key, value in operations.items()
        }

    normalized_old_paths = {
        path: normalize_operations(operations)
        for path, operations in old_paths.items()
    }
    normalized_new_paths = {
        path: normalize_operations(operations)
        for path, operations in new_paths.items()
    }

    # Compare endpoints and operations.
    for path, old_operations in normalized_old_paths.items():
        new_operations = normalized_new_paths.get(path)

        if new_operations is None:
            add_change(
                "endpoint_removed", "breaking", path, None,
                f"Endpoint {path} was removed."
            )
            continue

        for method, old_operation in old_operations.items():
            if method not in HTTP_METHODS:
                continue

            if method not in new_operations:
                add_change(
                    "method_removed", "breaking", path, method,
                    f"{method.upper()} {path} was removed."
                )
                continue

            new_operation = new_operations[method]

            # Compare request parameters, including path-level parameters.
            old_parameters = (
                old_operations.get("parameters", [])
                + old_operation.get("parameters", [])
            )
            new_parameters = (
                new_operations.get("parameters", [])
                + new_operation.get("parameters", [])
            )

            old_parameter_map = {
                (p.get("name"), p.get("in")): p
                for p in old_parameters
                if isinstance(p, dict)
            }
            new_parameter_map = {
                (p.get("name"), p.get("in")): p
                for p in new_parameters
                if isinstance(p, dict)
            }

            for key, old_parameter in old_parameter_map.items():
                name, location = key

                if key not in new_parameter_map:
                    add_change(
                        "parameter_removed", "breaking", path, method,
                        f"Parameter '{name}' in '{location}' was removed "
                        f"from {method.upper()} {path}."
                    )
                elif (
                    not old_parameter.get("required", False)
                    and new_parameter_map[key].get("required", False)
                ):
                    add_change(
                        "parameter_became_required", "breaking", path, method,
                        f"Parameter '{name}' in '{location}' is now required."
                    )

            # Compare request body schemas.
            old_body = old_operation.get("requestBody", {})
            new_body = new_operation.get("requestBody", {})

            if isinstance(old_body, dict) and isinstance(new_body, dict):
                old_content = old_body.get("content", {})
                new_content = new_body.get("content", {})

                for content_type, old_media in old_content.items():
                    new_media = new_content.get(content_type)

                    if new_media is None:
                        add_change(
                            "request_content_type_removed", "breaking",
                            path, method,
                            f"Request content type '{content_type}' was removed."
                        )
                        continue

                    _compare_schema_fields(
                        old_media.get("schema", {}),
                        new_media.get("schema", {}),
                        path,
                        method,
                        add_change,
                        location="request",
                        old_spec=old_spec,
                        new_spec=new_spec
                    )
            # Compare response status codes, media types, and schemas.
            old_responses = old_operation.get("responses", {})
            new_responses = new_operation.get("responses", {})

            for status_code, old_response in old_responses.items():
                new_response = new_responses.get(status_code)

                if new_response is None:
                    add_change(
                        "response_removed", "breaking", path, method,
                        f"Response status code '{status_code}' was removed "
                        f"from {method.upper()} {path}."
                    )
                    continue

                old_content = old_response.get("content", {})
                new_content = new_response.get("content", {})

                for content_type, old_media in old_content.items():
                    new_media = new_content.get(content_type)

                    if new_media is None:
                        add_change(
                            "response_content_type_removed", "breaking",
                            path, method,
                            f"Response content type '{content_type}' was removed."
                        )
                        continue

                    _compare_schema_fields(
                        old_media.get("schema", {}),
                        new_media.get("schema", {}),
                        path,
                        method,
                        add_change,
                        location="response",
                        old_spec=old_spec,
                        new_spec=new_spec
                    )

    # Detect newly added endpoints and methods.
    for path, new_operations in normalized_new_paths.items():
        old_operations = normalized_old_paths.get(path, {})

        if path not in normalized_old_paths:
            add_change(
                "endpoint_added", "non_breaking", path, None,
                f"New endpoint {path} was added."
            )
            continue

        for method in new_operations:
            if method not in HTTP_METHODS:
                continue

            if method not in old_operations:
                add_change(
                    "method_added", "non_breaking", path, method,
                    f"{method.upper()} {path} was added."
                )

    return {
        "total_changes": len(changes),
        "breaking_changes": sum(
            change["severity"] == "breaking" for change in changes
        ),
        "potentially_breaking_changes": sum(
            change["severity"] == "potentially_breaking"
            for change in changes
        ),
        "non_breaking_changes": sum(
            change["severity"] == "non_breaking" for change in changes
        ),
        "changes": changes
    }
