HTTP_METHODS = {
    "get", "post", "put", "patch", "delete",
    "options", "head", "trace"
}


def detect_api_changes(old_spec, new_spec):
    """
    Compare an existing OpenAPI baseline with a new specification.

    Detects:
    1. Removed endpoints and HTTP methods.
    2. Added endpoints and HTTP methods.
    3. Removed request parameters.
    4. Newly required request parameters.
    5. Changed request body schemas.
    6. Removed response status codes.
    7. Removed response fields.
    8. Newly required response fields.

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

    # --------------------------------------------------
    # 1. Detect removed and added endpoints/methods
    # --------------------------------------------------

    for path, old_operations in old_paths.items():
        new_operations = new_paths.get(path)

        if new_operations is None:
            add_change(
                "endpoint_removed",
                "breaking",
                path,
                None,
                f"Endpoint {path} was removed."
            )
            continue

        for method, old_operation in old_operations.items():
            if method.lower() not in HTTP_METHODS:
                continue

            if method not in new_operations:
                add_change(
                    "method_removed",
                    "breaking",
                    path,
                    method,
                    f"{method.upper()} {path} was removed."
                )
                continue

            new_operation = new_operations[method]

            # ------------------------------------------
            # 2. Compare request parameters
            # ------------------------------------------

            old_parameters = old_operation.get("parameters", [])
            new_parameters = new_operation.get("parameters", [])

            # OpenAPI permits parameters at path level.
            old_parameters = (
                old_operations.get("parameters", []) + old_parameters
            )
            new_parameters = (
                new_operations.get("parameters", []) + new_parameters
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
                parameter_name, location = key

                if key not in new_parameter_map:
                    add_change(
                        "parameter_removed",
                        "breaking",
                        path,
                        method,
                        f"Parameter '{parameter_name}' in '{location}' "
                        f"was removed from {method.upper()} {path}."
                    )
                    continue

                new_parameter = new_parameter_map[key]

                if (
                    not old_parameter.get("required", False)
                    and new_parameter.get("required", False)
                ):
                    add_change(
                        "parameter_became_required",
                        "breaking",
                        path,
                        method,
                        f"Parameter '{parameter_name}' in '{location}' "
                        "is now required."
                    )

            # ------------------------------------------
            # 3. Compare request body schemas
            # ------------------------------------------

            old_body = old_operation.get("requestBody", {})
            new_body = new_operation.get("requestBody", {})

            if (
                isinstance(old_body, dict)
                and isinstance(new_body, dict)
                and old_body
            ):
                old_content = old_body.get("content", {})
                new_content = new_body.get("content", {})

                for content_type, old_media in old_content.items():
                    new_media = new_content.get(content_type)

                    if new_media is None:
                        add_change(
                            "request_content_type_removed",
                            "breaking",
                            path,
                            method,
                            f"Request content type '{content_type}' "
                            f"was removed from {method.upper()} {path}."
                        )
                        continue

                    old_schema = old_media.get("schema", {})
                    new_schema = new_media.get("schema", {})

                    old_required = set(old_schema.get("required", []))
                    new_required = set(new_schema.get("required", []))

                    for field in sorted(new_required - old_required):
                        add_change(
                            "request_field_became_required",
                            "breaking",
                            path,
                            method,
                            f"Request field '{field}' is now required "
                            f"by {method.upper()} {path}."
                        )

                    old_properties = old_schema.get("properties", {})
                    new_properties = new_schema.get("properties", {})

                    for field in sorted(old_properties.keys() - new_properties.keys()):
                        add_change(
                            "request_field_removed",
                            "breaking",
                            path,
                            method,
                            f"Request field '{field}' was removed "
                            f"from {method.upper()} {path}."
                        )

            # ------------------------------------------
            # 4. Compare response status codes and fields
            # ------------------------------------------

            old_responses = old_operation.get("responses", {})
            new_responses = new_operation.get("responses", {})

            for status_code, old_response in old_responses.items():
                new_response = new_responses.get(status_code)

                if new_response is None:
                    add_change(
                        "response_removed",
                        "breaking",
                        path,
                        method,
                        f"Response status code '{status_code}' "
                        f"was removed from {method.upper()} {path}."
                    )
                    continue

                old_content = old_response.get("content", {})
                new_content = new_response.get("content", {})

                for content_type, old_media in old_content.items():
                    new_media = new_content.get(content_type)

                    if new_media is None:
                        add_change(
                            "response_content_type_removed",
                            "breaking",
                            path,
                            method,
                            f"Response content type '{content_type}' "
                            f"was removed from {method.upper()} {path}."
                        )
                        continue

                    old_schema = old_media.get("schema", {})
                    new_schema = new_media.get("schema", {})

                    # Array responses store object fields under items.
                    old_object_schema = old_schema.get("items", old_schema)
                    new_object_schema = new_schema.get("items", new_schema)

                    old_properties = old_object_schema.get("properties", {})
                    new_properties = new_object_schema.get("properties", {})

                    for field in sorted(old_properties.keys() - new_properties.keys()):
                        add_change(
                            "response_field_removed",
                            "breaking",
                            path,
                            method,
                            f"Response field '{field}' was removed "
                            f"from {method.upper()} {path}."
                        )

                    old_required = set(old_object_schema.get("required", []))
                    new_required = set(new_object_schema.get("required", []))

                    for field in sorted(new_required - old_required):
                        if field in old_properties:
                            add_change(
                                "response_field_became_required",
                                "potentially_breaking",
                                path,
                                method,
                                f"Response field '{field}' is now required "
                                f"by the API contract."
                            )

    # Detect added endpoints and methods.
    for path, new_operations in new_paths.items():
        old_operations = old_paths.get(path, {})

        if path not in old_paths:
            add_change(
                "endpoint_added",
                "non_breaking",
                path,
                None,
                f"New endpoint {path} was added."
            )
            continue

        for method in new_operations:
            if method.lower() not in HTTP_METHODS:
                continue

            if method not in old_operations:
                add_change(
                    "method_added",
                    "non_breaking",
                    path,
                    method,
                    f"{method.upper()} {path} was added."
                )

    return {
        "total_changes": len(changes),
        "breaking_changes": sum(
            change["severity"] == "breaking"
            for change in changes
        ),
        "potentially_breaking_changes": sum(
            change["severity"] == "potentially_breaking"
            for change in changes
        ),
        "non_breaking_changes": sum(
            change["severity"] == "non_breaking"
            for change in changes
        ),
        "changes": changes
    }