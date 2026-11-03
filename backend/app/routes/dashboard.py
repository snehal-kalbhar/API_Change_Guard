from flask import Blueprint, jsonify

from app.services.project_service import (
    get_all_projects,
    get_all_comparisons,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard/summary", methods=["GET"])
def get_dashboard_summary():
    try:
        projects = get_all_projects()
        comparisons = get_all_comparisons()

        total_projects = len(projects)
        api_changes_detected = 0
        breaking_changes = 0
        critical_issues = 0
        recent_activity = []

        for comparison in comparisons:
            if not isinstance(comparison, dict):
                continue

            report = comparison.get("change_report", {})

            if not isinstance(report, dict):
                continue

            changes = report.get("changes", [])

            if not isinstance(changes, list):
                continue

            api_changes_detected += len(changes)

            for change in changes:
                if not isinstance(change, dict):
                    continue

                change_type = str(change.get("type", "")).lower()
                severity = str(change.get("severity", "")).lower()

                if (
                    change.get("breaking") is True
                    or "breaking" in change_type
                ):
                    breaking_changes += 1

                if severity == "critical":
                    critical_issues += 1

            recent_activity.append({
                "comparison_id": comparison.get("comparison_id"),
                "project_id": comparison.get("project_id"),
                "project_name": comparison.get("project_name", "Unknown Project"),
                "created_at": comparison.get("created_at"),
                "changes_count": len(changes),
            })

        recent_activity.sort(
            key=lambda item: item.get("created_at") or "",
            reverse=True,
        )

        return jsonify({
            "success": True,
            "total_projects": total_projects,
            "api_changes_detected": api_changes_detected,
            "breaking_changes": breaking_changes,
            "critical_issues": critical_issues,
            "recent_activity": recent_activity[:10],
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "message": "Unable to load dashboard summary.",
            "error": str(error),
        }), 500